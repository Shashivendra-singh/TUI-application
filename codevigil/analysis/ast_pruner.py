"""
ast_pruner.py
AST-based context extraction for token optimization.
Extracts only changed/relevant code blocks — not full files.
Reduces token consumption by 60-80% on typical scans.
"""
from pathlib import Path
from typing import Optional
import subprocess

try:
    import tree_sitter_python as tspython
    import tree_sitter_javascript as tsjavascript
    import tree_sitter_typescript as tstypescript
    from tree_sitter import Language, Parser
    TREE_SITTER_AVAILABLE = True
except ImportError:
    TREE_SITTER_AVAILABLE = False


# ── Language Setup ────────────────────────────────────────────────

def _build_parsers() -> dict:
    if not TREE_SITTER_AVAILABLE:
        return {}
    return {
        ".py":  Parser(Language(tspython.language())),
        ".js":  Parser(Language(tsjavascript.language())),
        ".ts":  Parser(Language(tstypescript.language_typescript())),
        ".tsx": Parser(Language(tstypescript.language_tsx())),
    }

PARSERS = _build_parsers()


# ── Git Diff ──────────────────────────────────────────────────────

def get_changed_lines(file_path: str, base_ref: str = "main") -> list[int]:
    """Return list of changed line numbers in file vs base_ref."""
    try:
        result = subprocess.run(
            ["git", "diff", f"{base_ref}...HEAD", "--unified=0", "--", file_path],
            capture_output=True, text=True
        )
        changed_lines = []
        for line in result.stdout.split('\n'):
            if line.startswith('@@'):
                # Parse @@ -old +new,count @@
                import re
                match = re.search(r'\+(\d+)(?:,(\d+))?', line)
                if match:
                    start = int(match.group(1))
                    count = int(match.group(2) or 1)
                    changed_lines.extend(range(start, start + count))
        return changed_lines
    except Exception:
        return []


# ── AST Extraction ────────────────────────────────────────────────

def extract_relevant_blocks(
    file_path: str,
    changed_lines: list[int],
    include_context_lines: int = 5
) -> str:
    """
    Parse file with tree-sitter, return only functions/classes
    that contain changed lines. Falls back to line-range extraction
    if tree-sitter is unavailable.
    """
    path = Path(file_path)
    suffix = path.suffix.lower()
    source = path.read_text(encoding="utf-8", errors="replace")

    if not changed_lines:
        return source  # no diff info — return full file

    # Fallback: simple line-range extraction (no tree-sitter)
    if suffix not in PARSERS or not TREE_SITTER_AVAILABLE:
        return _line_range_extraction(source, changed_lines, include_context_lines)

    # Tree-sitter extraction
    parser = PARSERS[suffix]
    tree = parser.parse(source.encode())
    blocks = _find_containing_blocks(tree.root_node, set(changed_lines), source)

    if not blocks:
        return _line_range_extraction(source, changed_lines, include_context_lines)

    # Add file header for LLM context
    header = f"# File: {file_path}\n# Changed blocks extracted by AST pruner\n\n"
    return header + "\n\n# --- block separator ---\n\n".join(blocks)


def _find_containing_blocks(node, changed_lines: set, source: str) -> list[str]:
    """
    Walk AST, find function/class nodes that contain changed lines.
    Returns list of source code strings for those blocks.
    """
    TARGET_TYPES = {
        "function_definition",    # Python
        "class_definition",       # Python
        "function_declaration",   # JS/TS
        "method_definition",      # JS/TS
        "arrow_function",         # JS/TS
        "class_declaration",      # JS/TS
    }
    blocks = []

    def walk(node):
        if node.type in TARGET_TYPES:
            start_line = node.start_point[0] + 1  # tree-sitter is 0-indexed
            end_line   = node.end_point[0] + 1
            node_lines = set(range(start_line, end_line + 1))

            if node_lines & changed_lines:  # intersection — this block has changes
                lines = source.split('\n')
                block = '\n'.join(lines[node.start_point[0]:node.end_point[0] + 1])
                blocks.append(block)
                return  # don't recurse into matched block

        for child in node.children:
            walk(child)

    walk(node)
    return blocks


def _line_range_extraction(
    source: str,
    changed_lines: list[int],
    context: int = 5
) -> str:
    """Fallback: extract line ranges around changes when AST unavailable."""
    lines = source.split('\n')
    total = len(lines)
    ranges = set()

    for line_no in changed_lines:
        start = max(0, line_no - context - 1)
        end   = min(total, line_no + context)
        ranges.update(range(start, end))

    extracted = [lines[i] for i in sorted(ranges)]
    return '\n'.join(extracted)


# ── Public API ────────────────────────────────────────────────────

def prune_files_for_scan(
    file_paths: list[str],
    base_ref: str = "main",
    diff_only: bool = True
) -> dict[str, str]:
    """
    Main entry point for orchestrator.py.

    Args:
        file_paths: list of file paths to process
        base_ref: git ref to diff against
        diff_only: if True, extract only changed blocks; else return full files

    Returns:
        dict mapping file_path → pruned_content
    """
    MAX_FILE_CHARS = 50_000
    from codevigil.analysis.compressor import ContextCompressor
    compressor = ContextCompressor()
    
    result = {}
    total_chars_original = 0
    total_chars_pruned   = 0

    for fp in file_paths:
        try:
            original = Path(fp).read_text(encoding="utf-8", errors="replace")
            total_chars_original += len(original)

            # --- Bug 1 Fix: Hard truncation for huge files ---
            if len(original) > MAX_FILE_CHARS:
                original = original[:MAX_FILE_CHARS] + "\n\n# ... [TRUNCATED] ..."

            if diff_only:
                changed = get_changed_lines(fp, base_ref)
                pruned  = extract_relevant_blocks(fp, changed)
            else:
                pruned = original

            # --- Feature 1: Context Compression ---
            comp_source, reduction = compressor.compress(pruned, Path(fp).suffix)
            pruned = comp_source

            result[fp] = pruned
            total_chars_pruned += len(pruned)

        except Exception as e:
            result[fp] = f"# Error reading {fp}: {e}"


    # Log reduction stats to stderr
    if total_chars_original > 0:
        reduction = (1 - total_chars_pruned / total_chars_original) * 100
        import sys
        print(
            f"[AST Pruner] {len(file_paths)} files | "
            f"{total_chars_original:,} → {total_chars_pruned:,} chars | "
            f"{reduction:.1f}% reduction",
            file=sys.stderr
        )

    return result
