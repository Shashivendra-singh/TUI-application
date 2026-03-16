"""
tui/screens/onboard.py — First-run onboarding screen.

Shown automatically the first time CodeVigil is launched (no API key
is saved yet). Walks the user through:
  1. Choosing a provider
  2. Entering their API key
  3. Launching with a sample scan

Saves the key to ~/.codevigil/config.json and marks onboarding as done.
"""

from __future__ import annotations

from textual.app import ComposeResult
from textual.screen import Screen
from textual.widgets import Button, Footer, Header, Input, Label, MarkdownViewer, Static
from textual.containers import Container, Horizontal

from codevigil.tui.config import TUIConfig, PROVIDER_GROUPS


_WELCOME = """\
# 👋 Welcome to CodeVigil

**Senior-level AI code review — in your terminal.**

CodeVigil uses AI to find critical bugs, security vulnerabilities,
and architectural issues in your code — before they reach production.

### What you'll do next

1. **Choose a provider** (Google Gemini is free to start)
2. **Paste your API key** — stored locally, never sent to anyone
3. **Run your first scan**

> [!TIP]
> Get a free Gemini API key at [aistudio.google.com](https://aistudio.google.com)
"""


class OnboardScreen(Screen):
    """
    First-run onboarding wizard.

    Shown when no API key is configured. After completion, pushes HomeScreen.
    """

    BINDINGS = [("escape", "skip", "Skip")]

    def __init__(self):
        super().__init__()
        self.cfg = TUIConfig()
        self._selected_provider = "gemini-2.0-flash"

    def compose(self) -> ComposeResult:
        yield Header()

        with Container(id="setup-container"):
            yield MarkdownViewer(_WELCOME, show_table_of_contents=False, id="setup-title")

            # Provider quick-select (just the most common ones)
            yield Label("Step 1 — Choose your AI provider", id="setup-step1-label")

            quick_providers = [
                ("Google Gemini (free tier)", "gemini-2.0-flash"),
                ("Gemini 2.5 Pro",            "gemini-2.5-pro"),
                ("OpenAI GPT-4.1",             "gpt-4.1"),
                ("Anthropic Claude Sonnet",    "claude-sonnet-4-6"),
                ("DeepSeek",                   "deepseek"),
            ]

            with Container(id="provider-grid"):
                for label, key in quick_providers:
                    classes = "provider-btn -selected" if key == self._selected_provider else "provider-btn"
                    yield Button(label, id=f"prov-{key.replace('.','_')}", classes=classes)

            yield Label("Step 2 — Enter your API key", id="setup-step2-label")
            env_var = self.cfg.env_var_for(self._selected_provider)
            yield Label(f"Environment variable: [bold]{env_var}[/bold]", id="api-key-env-label")

            yield Input(
                placeholder="Paste your API key here...",
                password=True,
                id="api-key-input",
            )
            yield Static("", id="key-status")

            with Horizontal(id="button-row"):
                yield Button("Continue →", id="btn-continue", variant="success")
                yield Button("Skip for now", id="btn-skip")

        yield Footer()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        btn_id = event.button.id or ""

        if btn_id == "btn-skip":
            self.action_skip()
            return

        if btn_id == "btn-continue":
            self._save_and_continue()
            return

        if btn_id.startswith("prov-"):
            provider = btn_id[5:].replace("_", ".")
            self._select_provider(provider)

    def _select_provider(self, provider: str) -> None:
        for btn in self.query(".provider-btn"):
            btn.remove_class("-selected")
        try:
            self.query_one(f"#prov-{provider.replace('.','_')}", Button).add_class("-selected")
        except Exception:
            pass
        self._selected_provider = provider
        env_var = self.cfg.env_var_for(provider)
        self.query_one("#api-key-env-label", Label).update(
            f"Environment variable: [bold]{env_var}[/bold]"
        )

    def _save_and_continue(self) -> None:
        api_key = self.query_one("#api-key-input", Input).value.strip()
        if not api_key:
            self.query_one("#key-status", Static).update("⚠️  Please enter your API key first")
            return

        self.cfg.set_api_key(self._selected_provider, api_key)
        self.cfg.selected_provider = self._selected_provider

        # Mark onboarding complete
        import json
        from codevigil.tui.config import CONFIG_FILE, CONFIG_DIR
        raw = json.loads(CONFIG_FILE.read_text()) if CONFIG_FILE.exists() else {}
        raw["onboarded"] = True
        CONFIG_DIR.mkdir(parents=True, exist_ok=True)
        CONFIG_FILE.write_text(json.dumps(raw, indent=2))

        self.notify("✅ API key saved! Welcome to CodeVigil.", severity="information")
        self.app.pop_screen()

    def action_skip(self) -> None:
        self.app.pop_screen()
