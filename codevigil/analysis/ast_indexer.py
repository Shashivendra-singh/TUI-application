"""
codevigil/analysis/ast_indexer.py — One-time AST index builder.

Scans a repository, extracts function metadata using Python's AST module,
and saves a function map to `.codevigil/index.json`.

Usage:
    from codevigil.analysis.ast_indexer import ASTIndexer
    indexer = ASTIndexer("/path/to/repo")
    indexer.build()         # Full index
    indexer.build_diff()    # Only changed files (via git diff)
"""

import ast
import json
import subprocess
from pathlib import Path
from typing import Optional


INDEX_DIR = ".codevigil"
INDEX_FILE = "index.json"

# Skip these directories during indexing
SKIP_DIRS = {
    ".git", ".venv", "venv", "node_modules", "__pycache__",
    ".tox", ".eggs", "dist", "build", ".codevigil", ".mypy_cache",
}


class ASTIndexer:
    """Builds and maintains an AST-based function index for a repository."""

    def __init__(self, repo_path: str):
        self.repo_path = Path(repo_path).resolve()
        self.index_dir = self.repo_path / INDEX_DIR
        self.index_file = self.index_dir / INDEX_FILE
        self._index: dict = {}

    # ── Build full index ──────────────────────────────────────────────────

    def build(self) -> dict:
        """Scan all Python files and build the function index."""
        self.index_dir.mkdir(parents=True, exist_ok=True)
        self._index = {}

        for py_file in self._iter_python_files():
            functions = self._parse_file(py_file)
            if functions:
                rel_path = str(py_file.relative_to(self.repo_path))
                self._index[rel_path] = functions

        self._save()
        return self._index

    # ── Incremental index via git diff ────────────────────────────────────

    def build_diff(self) -> dict:
        """Only re-index files changed since last commit (via git diff)."""
        self._load()

        changed_files = self._git_changed_files()
        if not changed_files:
            return self._index

        for rel_path in changed_files:
            full_path = self.repo_path / rel_path
            if full_path.exists() and full_path.suffix == ".py":
                functions = self._parse_file(full_path)
                if functions:
                    self._index[rel_path] = functions
                elif rel_path in self._index:
                    del self._index[rel_path]
            elif rel_path in self._index:
                # File was deleted
                del self._index[rel_path]

        self._save()
        return self._index

    # ── Query the index ───────────────────────────────────────────────────

    def load(self) -> dict:
        """Load the index from disk."""
        self._load()
        return self._index

    def get_functions(self, file_path: str) -> list[dict]:
        """Get all functions for a given file."""
        self._load()
        return self._index.get(file_path, [])

    def search_function(self, func_name: str) -> list[dict]:
        """Search for a function by name across the repo."""
        self._load()
        results = []
        for file_path, functions in self._index.items():
            for func in functions:
                if func["function"] == func_name:
                    results.append({"file": file_path, **func})
        return results

    def get_stats(self) -> dict:
        """Return index statistics."""
        self._load()
        total_files = len(self._index)
        total_functions = sum(len(funcs) for funcs in self._index.values())
        return {
            "files": total_files,
            "functions": total_functions,
            "index_path": str(self.index_file),
        }

    # ── Internal methods ──────────────────────────────────────────────────

    def _iter_python_files(self):
        """Yield all .py files in the repo, skipping excluded dirs."""
        for py_file in self.repo_path.rglob("*.py"):
            # Skip files in excluded directories
            parts = py_file.relative_to(self.repo_path).parts
            if any(part in SKIP_DIRS for part in parts):
                continue
            yield py_file

    def _parse_file(self, file_path: Path) -> list[dict]:
        """Parse a Python file and extract function/class metadata."""
        try:
            source = file_path.read_text(encoding="utf-8", errors="ignore")
            tree = ast.parse(source)
        except (SyntaxError, Exception):
            return []

        source_lines = source.splitlines()
        functions = []

        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                # Extract function arguments
                args = [arg.arg for arg in node.args.args]

                # Extract called functions/methods
                calls = self._extract_calls(node)

                # Extract decorators
                decorators = []
                for dec in node.decorator_list:
                    if isinstance(dec, ast.Name):
                        decorators.append(dec.id)
                    elif isinstance(dec, ast.Attribute):
                        decorators.append(dec.attr)

                functions.append({
                    "function": node.name,
                    "args": args,
                    "decorators": decorators,
                    "calls": calls,
                    "start": node.lineno,
                    "end": node.end_lineno or node.lineno,
                    "is_async": isinstance(node, ast.AsyncFunctionDef),
                })

            elif isinstance(node, ast.ClassDef):
                # Also index class names
                methods = []
                for item in node.body:
                    if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
                        methods.append(item.name)

                functions.append({
                    "function": f"class:{node.name}",
                    "args": [],
                    "decorators": [],
                    "calls": methods,
                    "start": node.lineno,
                    "end": node.end_lineno or node.lineno,
                    "is_async": False,
                })

        return functions

    def _extract_calls(self, func_node: ast.AST) -> list[str]:
        """Extract function/method calls within a function body."""
        calls = []
        for node in ast.walk(func_node):
            if isinstance(node, ast.Call):
                if isinstance(node.func, ast.Name):
                    calls.append(node.func.id)
                elif isinstance(node.func, ast.Attribute):
                    # e.g. db.execute() → "db.execute"
                    if isinstance(node.func.value, ast.Name):
                        calls.append(f"{node.func.value.id}.{node.func.attr}")
                    else:
                        calls.append(node.func.attr)
        return list(set(calls))  # dedupe

    def _git_changed_files(self) -> list[str]:
        """Get list of files changed since last commit via git diff."""
        try:
            result = subprocess.run(
                ["git", "diff", "--name-only", "HEAD"],
                capture_output=True, text=True, timeout=5,
                cwd=str(self.repo_path),
            )
            if result.returncode == 0:
                return [f.strip() for f in result.stdout.splitlines() if f.strip()]

            # Also include untracked files
            result2 = subprocess.run(
                ["git", "ls-files", "--others", "--exclude-standard"],
                capture_output=True, text=True, timeout=5,
                cwd=str(self.repo_path),
            )
            if result2.returncode == 0:
                return [f.strip() for f in result2.stdout.splitlines() if f.strip()]

        except Exception:
            pass
        return []

    def _save(self) -> None:
        """Save index to disk."""
        self.index_dir.mkdir(parents=True, exist_ok=True)
        self.index_file.write_text(json.dumps(self._index, indent=2))

    def _load(self) -> None:
        """Load index from disk if it exists."""
        if self._index:
            return  # Already loaded
        if self.index_file.exists():
            try:
                self._index = json.loads(self.index_file.read_text())
            except (json.JSONDecodeError, Exception):
                self._index = {}
