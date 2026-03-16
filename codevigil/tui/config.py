"""
tui/config.py — Persistent TUI configuration stored in ~/.codevigil/config.toml

Stores:
  - Selected provider alias
  - API keys (per provider)
  - Default scan options

All operations are synchronous (no async needed — file I/O is fast).
"""

from __future__ import annotations

import os
import json
from pathlib import Path
from typing import Optional

# Config directory: ~/.codevigil/
CONFIG_DIR = Path.home() / ".codevigil"
CONFIG_FILE = CONFIG_DIR / "config.json"

# Known providers and the env-var they read from
PROVIDER_ENV_VARS: dict[str, str] = {
    "gemini-2.5-pro":              "GOOGLE_API_KEY",
    "gemini-2.0-flash":            "GOOGLE_API_KEY",
    "gpt-4.1":                     "OPENAI_API_KEY",
    "gpt-5-mini":                  "OPENAI_API_KEY",
    "claude-sonnet-4-6":           "ANTHROPIC_API_KEY",
    "claude-opus-4-6":             "ANTHROPIC_API_KEY",
    "deepseek":                    "DEEPSEEK_API_KEY",
    "codestral":                   "MISTRAL_API_KEY",
    "llama3":                      "OLLAMA_API_KEY",
    "qwen3":                       "DASHSCOPE_API_KEY",
}

# Provider display groups for the TUI picker
PROVIDER_GROUPS: dict[str, list[str]] = {
    "Google Gemini": ["gemini-2.5-pro", "gemini-2.0-flash"],
    "OpenAI":        ["gpt-4.1", "gpt-5-mini"],
    "Anthropic":     ["claude-sonnet-4-6", "claude-opus-4-6"],
    "Open Source":   ["deepseek", "codestral", "llama3", "qwen3"],
}


def _load_raw() -> dict:
    if CONFIG_FILE.exists():
        try:
            return json.loads(CONFIG_FILE.read_text())
        except Exception:
            return {}
    return {}


def _save_raw(data: dict) -> None:
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    CONFIG_FILE.write_text(json.dumps(data, indent=2))


class TUIConfig:
    """Read/write persistent TUI configuration."""

    def __init__(self):
        self._data = _load_raw()
        
        # Hydrate os.environ with saved API keys on boot so LangChain providers can authenticate
        stored_keys = self._data.get("api_keys", {})
        for env_var, key in stored_keys.items():
            if key and env_var not in os.environ:
                os.environ[env_var] = key

        github_token = self._data.get("github_token", "")
        if github_token and "GITHUB_TOKEN" not in os.environ:
            os.environ["GITHUB_TOKEN"] = github_token

    @property
    def github_token(self) -> str:
        return os.environ.get("GITHUB_TOKEN", self._data.get("github_token", ""))

    @github_token.setter
    def github_token(self, value: str) -> None:
        if value:
            self._data["github_token"] = value
            os.environ["GITHUB_TOKEN"] = value
            _save_raw(self._data)

    # ── Provider ──────────────────────────────────────────────────────────────

    @property
    def selected_provider(self) -> str:
        return self._data.get("provider", "gemini-2.0-flash")

    @selected_provider.setter
    def selected_provider(self, value: str) -> None:
        self._data["provider"] = value
        _save_raw(self._data)

    # ── API Keys ─────────────────────────────────────────────────────────────

    def get_api_key(self, provider: str) -> str:
        """Return saved API key for the provider (falls back to env var)."""
        env_var = PROVIDER_ENV_VARS.get(provider, "")
        # Prefer env var (live session) over stored value
        env_val = os.environ.get(env_var, "")
        if env_val:
            return env_val
        return self._data.get("api_keys", {}).get(env_var, "")

    def set_api_key(self, provider: str, key: str) -> None:
        """Persist an API key and also set it in the current process env."""
        env_var = PROVIDER_ENV_VARS.get(provider, "")
        if not env_var:
            return
        if "api_keys" not in self._data:
            self._data["api_keys"] = {}
        self._data["api_keys"][env_var] = key
        os.environ[env_var] = key  # make it available immediately
        _save_raw(self._data)
        try:
            from codevigil.providers.factory import ProviderFactory
            ProviderFactory.reload()
        except ImportError:
            pass

    def has_api_key(self, provider: str) -> bool:
        return bool(self.get_api_key(provider))

    # ── Last scan path ────────────────────────────────────────────────────────

    @property
    def last_scan_path(self) -> str:
        return self._data.get("last_scan_path", "")

    @last_scan_path.setter
    def last_scan_path(self, value: str) -> None:
        self._data["last_scan_path"] = value
        _save_raw(self._data)

    # ── Env var name for the selected provider ────────────────────────────────

    def env_var_for(self, provider: str) -> str:
        return PROVIDER_ENV_VARS.get(provider, "API_KEY")
