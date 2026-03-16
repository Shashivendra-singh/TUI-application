"""
tui/screens/setup.py — Provider & API Key setup screen.

Lets the user select a provider, enter their API key,
and saves both to ~/.codevigil/config.json.
"""

from __future__ import annotations

from textual.app import ComposeResult
from textual.screen import Screen
from textual.widgets import (
    Button, Header, Footer, Input, Label, Static
)
from textual.containers import Container, Horizontal, Vertical

from codevigil.tui.config import TUIConfig, PROVIDER_GROUPS


class ProviderSetupScreen(Screen):
    """Provider selection and API key entry screen."""

    BINDINGS = [
        ("escape", "app.pop_screen", "Back"),
    ]

    def __init__(self):
        super().__init__()
        self.cfg = TUIConfig()
        self._selected = self.cfg.selected_provider

    def compose(self) -> ComposeResult:
        yield Header()

        with Container(id="setup-container"):
            yield Static("CFG  Provider & API Key Setup", id="setup-title")

            # Provider buttons — all providers in one flat grid
            all_providers: list[str] = []
            for providers in PROVIDER_GROUPS.values():
                all_providers.extend(providers)

            with Container(id="provider-grid"):
                for p in all_providers:
                    classes = "provider-btn -selected" if p == self._selected else "provider-btn"
                    yield Button(p, id=f"prov-{p.replace('.', '_')}", classes=classes)

            # API key input
            with Container(id="api-key-container"):
                env_var = self.cfg.env_var_for(self._selected)
                yield Label(f"API Key  ({env_var})", id="api-key-label")
                current_key = self.cfg.get_api_key(self._selected)
                masked = "●" * min(len(current_key), 16) if current_key else ""
                yield Input(
                    placeholder="Paste your API key here...",
                    value=masked if masked else "",
                    password=True,
                    id="api-key-input",
                )
                yield Static("", id="key-status")

            with Container(id="github-key-container"):
                yield Label("GitHub Token (GITHUB_TOKEN) [for PR Review]", id="github-key-label")
                current_gh = self.cfg.github_token
                gh_masked = "●" * min(len(current_gh), 16) if current_gh else ""
                yield Input(
                    placeholder="Paste your GitHub token here...",
                    value=gh_masked if gh_masked else "",
                    password=True,
                    id="github-key-input",
                )
                yield Static("✅ Key already saved" if current_gh else "", id="gh-status")

            with Horizontal(id="button-row"):
                yield Button("💾  Save Key", id="btn-save-key", variant="success")
                yield Button("← Back", id="btn-back")

        yield Footer()

    # ── Events ────────────────────────────────────────────────────────────────

    def on_button_pressed(self, event: Button.Pressed) -> None:
        btn_id = event.button.id or ""

        if btn_id == "btn-back":
            self.app.pop_screen()
            return

        if btn_id == "btn-save-key":
            self._save_key()
            self._save_github_key()
            return

        # Provider button — extract provider name from id
        if btn_id.startswith("prov-"):
            provider = btn_id[5:].replace("_", ".")
            self._select_provider(provider)

    def _select_provider(self, provider: str) -> None:
        """Update selection visuals and refresh the API key field."""
        # Clear -selected from all buttons
        for btn in self.query(".provider-btn"):
            btn.remove_class("-selected")

        # Highlight the chosen one
        safe_id = f"prov-{provider.replace('.', '_')}"
        try:
            chosen = self.query_one(f"#{safe_id}", Button)
            chosen.add_class("-selected")
        except Exception:
            pass

        self._selected = provider
        self.cfg.selected_provider = provider

        # Update the API key label and clear the input
        env_var = self.cfg.env_var_for(provider)
        self.query_one("#api-key-label", Label).update(f"API Key  ({env_var})")

        current_key = self.cfg.get_api_key(provider)
        api_input = self.query_one("#api-key-input", Input)
        api_input.value = "●" * min(len(current_key), 16) if current_key else ""

        status = self.query_one("#key-status", Static)
        if current_key:
            status.update("✅ Key already saved")
        else:
            status.update("")

    def _save_key(self) -> None:
        """Save the entered API key."""
        api_input = self.query_one("#api-key-input", Input)
        raw_key = api_input.value.strip()

        if not raw_key or set(raw_key) == {"●"}:
            self.query_one("#key-status", Static).update("⚠️ No key entered")
            return

        self._validate_and_save_key(self._selected, raw_key)

    from textual import work
    @work(exclusive=True, thread=True)
    def _validate_and_save_key(self, provider: str, raw_key: str) -> None:
        def update_status(text: str):
            self.app.call_from_thread(self.query_one("#key-status", Static).update, text)
            
        update_status("⏳ Validating key...")
        try:
            if provider == "openai":
                from openai import OpenAI
                OpenAI(api_key=raw_key).models.list()
            elif provider == "anthropic":
                from anthropic import Anthropic
                Anthropic(api_key=raw_key).messages.create(
                    model="claude-3-haiku-20240307", 
                    messages=[{"role": "user", "content": "hi"}], 
                    max_tokens=1
                )
            elif provider == "google.genai":
                import google.generativeai as genai
                genai.configure(api_key=raw_key)
                list(genai.list_models())
            
            # success!
            self.cfg.set_api_key(provider, raw_key)
            update_status("[green]API key verified and saved[/green]")
            def mask():
                self.query_one("#api-key-input", Input).value = "●" * min(len(raw_key), 16)
            self.app.call_from_thread(mask)

        except Exception as e:
            update_status(f"[red]API key invalid — please check and re-enter[/red]")

    def _save_github_key(self) -> None:
        """Save the entered GitHub token."""
        api_input = self.query_one("#github-key-input", Input)
        raw_key = api_input.value.strip()

        if not raw_key or set(raw_key) == {"●"}:
            return

        self.cfg.github_token = raw_key
        self.query_one("#gh-status", Static).update("✅ Key saved!")

        # Mask the input
        api_input.value = "●" * min(len(raw_key), 16)
