"""
codevigil/analysis/context_builder.py — Build structured LLM context.

Takes AST index + security signals and creates focused prompts
that a small model (135M) can handle effectively.

The key principle: LLM EXPLAINS findings, it doesn't DETECT them.

Usage:
    from codevigil.analysis.context_builder import ContextBuilder
    builder = ContextBuilder("/path/to/repo")
    context = builder.build_scan_context("auth/login.py")
    # → structured context string ready for the LLM
"""

from pathlib import Path
from typing import Optional

from codevigil.analysis.ast_indexer import ASTIndexer
from codevigil.tui.preprocessor import detect_security_signals, format_signals_for_llm


# Limits to keep prompts small for 135M model
MAX_FUNCTIONS_PER_FILE = 3
MAX_LINES_PER_FUNCTION = 80
MAX_FILES_PER_SCAN = 10


class ContextBuilder:
    """Builds structured, size-limited context for the LLM from AST index."""

    def __init__(self, repo_path: str):
        self.repo_path = Path(repo_path).resolve()
        self.indexer = ASTIndexer(str(self.repo_path))

    def ensure_index(self) -> None:
        """Build index if it doesn't exist, otherwise load it."""
        if not self.indexer.index_file.exists():
            self.indexer.build()
        else:
            self.indexer.load()

    # ── Build context for a full scan ─────────────────────────────────────

    def build_scan_context(self, target_path: str) -> str:
        """
        Build scan context for a file or directory.
        Returns a structured string ready for the LLM.
        """
        self.ensure_index()
        target = Path(target_path)

        # Resolve relative paths against repo
        if not target.is_absolute():
            target = self.repo_path / target_path

        target = target.resolve()

        if target.is_file():
            return self._build_file_context(target)
        elif target.is_dir():
            return self._build_dir_context(target)

        return f"Target not found: {target_path}"

    # ── Build context for a specific function ─────────────────────────────

    def build_function_context(self, file_path: str, func_name: str) -> str:
        """Build context for a single function."""
        self.ensure_index()
        full_path = self.repo_path / file_path
        if not full_path.exists():
            return f"File not found: {file_path}"

        source_lines = full_path.read_text(
            encoding="utf-8", errors="ignore"
        ).splitlines()

        rel_path = str(full_path.relative_to(self.repo_path))
        functions = self.indexer.get_functions(rel_path)

        for func in functions:
            if func["function"] == func_name:
                return self._format_function(
                    rel_path, func, source_lines
                )

        return f"Function '{func_name}' not found in {file_path}"

    # ── Build context for code review query ───────────────────────────────

    def build_review_context(self, query: str) -> str:
        """
        Search the index for functions relevant to a query and build context.
        Simple keyword matching for now.
        """
        self.ensure_index()
        index = self.indexer.load()

        keywords = query.lower().split()
        matches = []

        for file_path, functions in index.items():
            for func in functions:
                # Match function name or arguments against keywords
                func_text = (
                    func["function"].lower()
                    + " " + " ".join(func.get("args", []))
                    + " " + " ".join(func.get("calls", []))
                ).lower()

                score = sum(1 for kw in keywords if kw in func_text)
                if score > 0:
                    matches.append((score, file_path, func))

        if not matches:
            return "No relevant functions found for this query."

        # Sort by relevance, take top matches
        matches.sort(key=lambda x: x[0], reverse=True)
        top_matches = matches[:MAX_FUNCTIONS_PER_FILE]

        parts = [f"REPOSITORY CONTEXT FOR: {query}", ""]
        for _, file_path, func in top_matches:
            full_path = self.repo_path / file_path
            if full_path.exists():
                source_lines = full_path.read_text(
                    encoding="utf-8", errors="ignore"
                ).splitlines()
                parts.append(self._format_function(file_path, func, source_lines))

        return "\n".join(parts)

    # ── Internal formatting ───────────────────────────────────────────────

    def _build_file_context(self, file_path: Path) -> str:
        """Build context for a single file."""
        try:
            source = file_path.read_text(encoding="utf-8", errors="ignore")
        except Exception:
            return f"Cannot read file: {file_path}"

        source_lines = source.splitlines()
        rel_path = str(file_path.relative_to(self.repo_path))
        functions = self.indexer.get_functions(rel_path)

        if not functions:
            # No functions in index, try parsing directly
            from codevigil.tui.preprocessor import extract_functions
            functions_raw = extract_functions(str(file_path))
            # Convert format
            functions = [
                {
                    "function": f["name"],
                    "args": f["args"],
                    "calls": [],
                    "start": f["line"],
                    "end": f["line"] + f["code"].count("\n"),
                }
                for f in functions_raw
            ]

        parts = [f"FILE: {rel_path}", ""]

        # Detect signals on entire file
        all_signals = detect_security_signals(source)
        if all_signals:
            parts.append(format_signals_for_llm(all_signals))
            parts.append("")

        # Add function details (limited)
        for func in functions[:MAX_FUNCTIONS_PER_FILE]:
            parts.append(self._format_function(rel_path, func, source_lines))

        return "\n".join(parts)

    def _build_dir_context(self, dir_path: Path) -> str:
        """Build context for a directory (limited to most relevant files)."""
        parts = [f"DIRECTORY SCAN: {dir_path.relative_to(self.repo_path)}", ""]

        files_processed = 0
        findings_total = 0

        for py_file in sorted(dir_path.rglob("*.py")):
            if files_processed >= MAX_FILES_PER_SCAN:
                parts.append(f"\n... and more files (showing top {MAX_FILES_PER_SCAN})")
                break

            # Skip test files and __init__.py for speed
            if py_file.name.startswith("test_") or py_file.name == "__init__.py":
                continue

            try:
                source = py_file.read_text(encoding="utf-8", errors="ignore")
            except Exception:
                continue

            signals = detect_security_signals(source)
            if signals:
                rel = str(py_file.relative_to(self.repo_path))
                parts.append(f"FILE: {rel}")
                parts.append(format_signals_for_llm(signals))
                parts.append("---")
                findings_total += len(signals)
                files_processed += 1

        if findings_total == 0:
            parts.append("No security signals detected in scanned files.")

        parts.insert(1, f"Total signals: {findings_total}")
        return "\n".join(parts)

    def _format_function(
        self,
        file_path: str,
        func: dict,
        source_lines: list[str],
    ) -> str:
        """Format a single function into structured context."""
        start = func.get("start", 1) - 1
        end = min(func.get("end", start + 1), start + MAX_LINES_PER_FUNCTION)
        code = "\n".join(source_lines[start:end])

        parts = [
            f"FUNCTION: {func['function']}()",
            f"FILE: {file_path}",
            f"ARGS: {', '.join(func.get('args', []))}",
        ]

        calls = func.get("calls", [])
        if calls:
            parts.append(f"CALLS: {', '.join(calls[:10])}")

        # Detect security signals in function code
        signals = detect_security_signals(code)
        if signals:
            parts.append("")
            for s in signals:
                parts.append(f"SIGNAL: {s['finding']} ({s['cwe']})")

        parts.append("")
        parts.append("CODE:")
        parts.append(code)
        parts.append("---")

        return "\n".join(parts)
