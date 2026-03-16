"""
codevigil/analysis/cache.py — Hash-based result caching.

Skips LLM calls for unchanged code by caching results keyed on
SHA256 hash of the code snippet.

Usage:
    from codevigil.analysis.cache import ResultCache
    cache = ResultCache("/path/to/repo")
    
    result = cache.get(code_snippet)
    if result is None:
        result = llm.generate(code_snippet)
        cache.set(code_snippet, result)
"""

import hashlib
import json
import time
from pathlib import Path
from typing import Optional


CACHE_DIR = ".codevigil/cache"
MAX_CACHE_AGE_SECONDS = 7 * 24 * 3600  # 1 week
MAX_CACHE_ENTRIES = 500


class ResultCache:
    """SHA256-based cache for LLM analysis results."""

    def __init__(self, repo_path: str):
        self.cache_dir = Path(repo_path).resolve() / CACHE_DIR
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self._cache: dict = {}
        self._loaded = False

    def _cache_file(self) -> Path:
        return self.cache_dir / "results.json"

    def _load(self) -> None:
        """Load cache from disk."""
        if self._loaded:
            return
        cf = self._cache_file()
        if cf.exists():
            try:
                self._cache = json.loads(cf.read_text())
            except (json.JSONDecodeError, Exception):
                self._cache = {}
        self._loaded = True

    def _save(self) -> None:
        """Save cache to disk."""
        self._cache_file().write_text(json.dumps(self._cache, indent=2))

    @staticmethod
    def _hash(code: str) -> str:
        """Generate SHA256 hash of code content."""
        return hashlib.sha256(code.encode("utf-8")).hexdigest()

    def get(self, code: str) -> Optional[str]:
        """
        Look up cached result for a code snippet.
        Returns the cached LLM response or None if not cached.
        """
        self._load()
        key = self._hash(code)
        entry = self._cache.get(key)

        if entry is None:
            return None

        # Check if cache entry is expired
        age = time.time() - entry.get("timestamp", 0)
        if age > MAX_CACHE_AGE_SECONDS:
            del self._cache[key]
            return None

        return entry.get("result")

    def set(self, code: str, result: str) -> None:
        """Cache an LLM result for a code snippet."""
        self._load()
        key = self._hash(code)

        self._cache[key] = {
            "result": result,
            "timestamp": time.time(),
        }

        # Evict oldest entries if cache is too large
        if len(self._cache) > MAX_CACHE_ENTRIES:
            # Sort by timestamp, keep newest
            sorted_keys = sorted(
                self._cache.keys(),
                key=lambda k: self._cache[k].get("timestamp", 0),
            )
            for old_key in sorted_keys[: len(self._cache) - MAX_CACHE_ENTRIES]:
                del self._cache[old_key]

        self._save()

    def clear(self) -> None:
        """Clear all cached results."""
        self._cache = {}
        self._loaded = True
        cf = self._cache_file()
        if cf.exists():
            cf.unlink()

    def stats(self) -> dict:
        """Return cache statistics."""
        self._load()
        return {
            "entries": len(self._cache),
            "max_entries": MAX_CACHE_ENTRIES,
            "cache_path": str(self.cache_dir),
        }
