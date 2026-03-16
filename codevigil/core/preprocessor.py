"""
core/preprocessor.py — Script-based code pre-processor for token reduction.

Strips noise from source files (docstrings, standalone comments, excess blank
lines) BEFORE they are sent to any LLM agent. Also detects trivially skippable
files so no AI call is made at all.

Design rules:
  - Pure Python only — no LLM calls, zero API cost.
  - NEVER remove: function/class signatures, logic, inline comments,
    variable assignments, or type annotations.
  - ONLY remove: standalone comment lines, module/class/function docstrings,
    and excess blank lines.
"""

from __future__ import annotations

import ast
import re
import textwrap
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional


# ---------------------------------------------------------------------------
# Result type
# ---------------------------------------------------------------------------

@dataclass
class PreprocessResult:
    """Result of pre-processing a single source file."""
    original_tokens: int     # estimated token count before processing
    cleaned_tokens: int      # estimated token count after processing
    reduction_pct: float     # percentage reduction, e.g. 38.2
    cleaned_source: str      # the stripped code to send to the AI
    was_skipped: bool        # True if the file is trivially not worth scanning
    skip_reason: str = ""    # e.g. "imports-only file"


# ---------------------------------------------------------------------------
# Token estimation
# ---------------------------------------------------------------------------

def estimate_tokens(text: str) -> int:
    """
    Fast token count estimate using a character-to-token ratio.

    Using chars / 3.5 — accurate to ±15% for GPT-4/Gemini tokenizers
    on typical source code.  No tiktoken import needed.
    """
    return max(1, int(len(text) / 3.5))


# ---------------------------------------------------------------------------
# Main processor
# ---------------------------------------------------------------------------

class CodePreprocessor:
    """
    Deterministic code pre-processor that strips noise before LLM analysis.

    Usage::

        preprocessor = CodePreprocessor()
        result = preprocessor.preprocess(file_path, language="python")

        if result.was_skipped:
            return  # don't even call the AI
        send_to_ai(result.cleaned_source)
    """

    def preprocess(self, file_path: Path, language: str) -> PreprocessResult:
        """
        Pre-process a source file and return a PreprocessResult.

        Parameters
        ----------
        file_path : Path
            Absolute path to the source file.
        language : str
            Language string as returned by BaseAgent._get_language():
            "python", "javascript", or "config".
        """
        try:
            source = file_path.read_text(encoding="utf-8", errors="ignore")
        except Exception:
            # If we can't read it, skip it — agent will handle the error too
            return PreprocessResult(
                original_tokens=0, cleaned_tokens=0, reduction_pct=0.0,
                cleaned_source="", was_skipped=True, skip_reason="unreadable file"
            )

        original_tokens = estimate_tokens(source)

        # --- Strip by language ---
        if language == "python":
            cleaned = self._strip_python(source)
        elif language == "javascript":
            cleaned = self._strip_javascript(source)
        else:
            # Config/YAML/TOML — only collapse blank lines
            cleaned = self._collapse_blank_lines(source)

        # --- Trivial skip check (after stripping) ---
        skip_reason = self._trivial_skip_reason(file_path, cleaned)
        if skip_reason:
            return PreprocessResult(
                original_tokens=original_tokens,
                cleaned_tokens=0,
                reduction_pct=100.0,
                cleaned_source=cleaned,
                was_skipped=True,
                skip_reason=skip_reason,
            )

        cleaned_tokens = estimate_tokens(cleaned)
        reduction = max(0.0, round((1 - cleaned_tokens / original_tokens) * 100, 1))

        return PreprocessResult(
            original_tokens=original_tokens,
            cleaned_tokens=cleaned_tokens,
            reduction_pct=reduction,
            cleaned_source=cleaned,
            was_skipped=False,
        )

    # -----------------------------------------------------------------------
    # Language-specific strippers
    # -----------------------------------------------------------------------

    def _strip_python(self, source: str) -> str:
        """Strip docstrings and standalone comments from Python source."""
        source = self._strip_python_docstrings(source)
        source = self._remove_standalone_comments(source, comment_char="#")
        source = self._collapse_blank_lines(source)
        return source.strip()

    def _strip_javascript(self, source: str) -> str:
        """Strip block comments and standalone line comments from JS/TS source."""
        source = self._strip_js_block_comments(source)
        source = self._remove_standalone_comments(source, comment_char="//")
        source = self._collapse_blank_lines(source)
        return source.strip()

    # -----------------------------------------------------------------------
    # Stripping primitives
    # -----------------------------------------------------------------------

    def _strip_python_docstrings(self, source: str) -> str:
        """
        Remove module-level, class-level, and function-level docstrings
        using Python's AST — this ensures we never accidentally remove
        string literals that are used as values.
        """
        try:
            tree = ast.parse(source)
        except SyntaxError:
            # Unparseable Python (e.g. Python 2 syntax) — fall back to regex
            return self._strip_triple_quoted_strings(source)

        lines = source.splitlines(keepends=True)
        # Collect line ranges of docstrings to remove
        ranges_to_remove: list[tuple[int, int]] = []

        for node in ast.walk(tree):
            if not isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            if not (node.body and isinstance(node.body[0], ast.Expr)):
                continue
            expr = node.body[0]
            if not isinstance(expr.value, ast.Constant) or not isinstance(expr.value.value, str):
                continue
            # ast uses 1-indexed line numbers
            start = expr.lineno - 1
            end = expr.end_lineno  # exclusive when used with lines[start:end]
            ranges_to_remove.append((start, end))

        if not ranges_to_remove:
            return source

        # Remove ranges in reverse order to not shift indices
        result_lines = list(lines)
        for start, end in sorted(ranges_to_remove, reverse=True):
            del result_lines[start:end]

        return "".join(result_lines)

    def _strip_triple_quoted_strings(self, source: str) -> str:
        """Fallback regex-based triple-quote stripper for non-parseable Python."""
        # Remove triple-double-quote and triple-single-quote docstrings
        source = re.sub(r'"""[\s\S]*?"""', '', source)
        source = re.sub(r"'''[\s\S]*?'''", '', source)
        return source

    def _strip_js_block_comments(self, source: str) -> str:
        """Remove /* ... */ block comments from JavaScript/TypeScript."""
        # Non-greedy match, handles multiline
        return re.sub(r'/\*[\s\S]*?\*/', '', source)

    def _remove_standalone_comments(self, source: str, comment_char: str) -> str:
        """
        Remove lines that are ONLY a comment (optionally preceded by whitespace).
        Inline comments (code on the same line) are preserved — they are
        architectural hints that help the AI understand intent.

        Examples removed:
            # This function does X
            // example comment to remove

        Examples kept (inline):
            x = 1  # nullable, see schema
            return val  // hot path
        """
        result_lines = []
        for line in source.splitlines(keepends=True):
            stripped = line.lstrip()
            if stripped.startswith(comment_char):
                # Pure comment line — skip it
                continue
            result_lines.append(line)
        return "".join(result_lines)

    def _collapse_blank_lines(self, source: str) -> str:
        """Reduce runs of more than 1 consecutive blank line to exactly 1."""
        return re.sub(r'\n{3,}', '\n\n', source)

    # -----------------------------------------------------------------------
    # Trivial skip detection
    # -----------------------------------------------------------------------

    def _trivial_skip_reason(self, file_path: Path, cleaned_source: str) -> Optional[str]:
        """
        Return a reason string if this file should be skipped entirely,
        or None if it should go to the AI.

        Rules (evaluated in order):
        1. Empty after stripping
        2. Pure import file
        3. Re-export __init__ (from X import Y only)
        4. Constants-only file (UPPER_CASE = value)
        5. Too short (< 8 non-blank lines)
        """
        non_blank_lines = [l for l in cleaned_source.splitlines() if l.strip()]

        # Rule 1 — empty
        if not non_blank_lines:
            return "empty after preprocessing"

        # Rule 2 — __init__.py re-export (check BEFORE general imports-only)
        if file_path.name == "__init__.py":
            reexport_pattern = re.compile(r'^\s*from \S+ import ')
            non_comment = [l for l in non_blank_lines if not l.lstrip().startswith("#")]
            if non_comment and all(reexport_pattern.match(l) for l in non_comment):
                return "re-export __init__ file"

        # Rule 3 — only imports
        import_pattern = re.compile(r'^\s*(import |from \S+ import )')
        if all(import_pattern.match(l) for l in non_blank_lines):
            return "imports-only file"

        # Rule 4 — pure constants (UPPER_CASE = ...)
        constant_pattern = re.compile(r'^\s*[A-Z_][A-Z0-9_]*\s*[=:]')
        non_import = [l for l in non_blank_lines if not import_pattern.match(l)]
        if non_import and all(constant_pattern.match(l) for l in non_import):
            return "constants-only file"

        # Rule 5 — too short (lowered to 6 to account for stripped docstrings)
        if len(non_blank_lines) < 6:
            return "too short to review (< 6 lines)"

        return None
