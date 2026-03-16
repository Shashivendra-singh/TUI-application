"""
tests/test_loader.py — Unit tests for ProjectLoader .gitignore support.

Covers:
  - .gitignore patterns are respected during _walk()
  - Files NOT in .gitignore are still included
  - Missing .gitignore doesn't break anything
  - Blank lines and comments in .gitignore are ignored
"""

import os
from pathlib import Path

import pytest

from codevigil.ingestion.loader import ProjectLoader


@pytest.fixture
def sandbox(tmp_path):
    """Create a sandbox directory mimicking the sandbox_dir structure."""
    sandbox_dir = tmp_path / "sandbox"
    sandbox_dir.mkdir()
    return sandbox_dir


@pytest.fixture
def loader_with_repo(sandbox):
    """
    Create a ProjectLoader whose project_root already exists
    (simulates after a clone/copy has happened).
    """
    loader = ProjectLoader(sandbox)
    loader.project_root.mkdir(parents=True, exist_ok=True)
    return loader


# ─────────────────────────────────────────────────────────────────────────────
# .gitignore loading
# ─────────────────────────────────────────────────────────────────────────────

class TestGitignoreLoading:

    def test_loads_valid_gitignore(self, loader_with_repo):
        gitignore = loader_with_repo.project_root / ".gitignore"
        gitignore.write_text("*.log\nbuild/\n# comment\n\nsecrets.txt\n")
        loader_with_repo._load_gitignore()
        assert loader_with_repo._gitignore_spec is not None

    def test_missing_gitignore_is_noop(self, loader_with_repo):
        loader_with_repo._load_gitignore()
        assert loader_with_repo._gitignore_spec is None

    def test_empty_gitignore_is_noop(self, loader_with_repo):
        gitignore = loader_with_repo.project_root / ".gitignore"
        gitignore.write_text("# only comments\n\n\n")
        loader_with_repo._load_gitignore()
        # pathspec with no patterns should still create a spec object
        # but nothing will match — test that no exception is raised


# ─────────────────────────────────────────────────────────────────────────────
# File filtering via _is_gitignored
# ─────────────────────────────────────────────────────────────────────────────

class TestGitignoreFiltering:

    def _setup(self, loader, patterns: str):
        gitignore = loader.project_root / ".gitignore"
        gitignore.write_text(patterns)
        loader._load_gitignore()

    def test_matches_exact_filename(self, loader_with_repo):
        self._setup(loader_with_repo, "secrets.txt\n")
        f = loader_with_repo.project_root / "secrets.txt"
        f.write_text("top secret")
        assert loader_with_repo._is_gitignored(f) is True

    def test_matches_glob_pattern(self, loader_with_repo):
        self._setup(loader_with_repo, "*.log\n")
        f = loader_with_repo.project_root / "app.log"
        f.write_text("log data")
        assert loader_with_repo._is_gitignored(f) is True

    def test_non_matching_file_not_excluded(self, loader_with_repo):
        self._setup(loader_with_repo, "*.log\n")
        f = loader_with_repo.project_root / "main.py"
        f.write_text("import os")
        assert loader_with_repo._is_gitignored(f) is False

    def test_nested_file_matches_directory_pattern(self, loader_with_repo):
        self._setup(loader_with_repo, "dist/\n")
        nested = loader_with_repo.project_root / "dist" / "bundle.js"
        nested.parent.mkdir(parents=True, exist_ok=True)
        nested.write_text("/* minified */")
        assert loader_with_repo._is_gitignored(nested) is True


# ─────────────────────────────────────────────────────────────────────────────
# Integration: _walk() respects .gitignore
# ─────────────────────────────────────────────────────────────────────────────

class TestWalkWithGitignore:

    def test_walk_excludes_gitignored_files(self, loader_with_repo):
        # Create files
        (loader_with_repo.project_root / "main.py").write_text("import os\nprint('hello')\n")
        (loader_with_repo.project_root / "secret.env").write_text("API_KEY=abc")

        # Ignore *.env files
        (loader_with_repo.project_root / ".gitignore").write_text("*.env\n")
        loader_with_repo._load_gitignore()

        files = list(loader_with_repo._walk(set()))
        names = [f.name for f in files]

        assert "main.py" in names
        assert "secret.env" not in names

    def test_walk_without_gitignore_includes_all(self, loader_with_repo):
        (loader_with_repo.project_root / "main.py").write_text("import os\nprint('hello')\n")
        (loader_with_repo.project_root / "config.yml").write_text("key: value\n")
        # No .gitignore

        files = list(loader_with_repo._walk(set()))
        names = [f.name for f in files]

        assert "main.py" in names
        assert "config.yml" in names
