"""
tui/widgets/model_selector.py — Compact provider+model selector widget.

A single-line pill that shows the currently selected provider and lets
the user cycle through providers with left/right arrow keys, or click
to open the full ProviderSetupScreen.
"""

from __future__ import annotations

from textual.app import ComposeResult
from textual.reactive import reactive
from textual.widget import Widget
from textual.widgets import Button, Label
from textual.containers import Horizontal

from codevigil.tui.config import TUIConfig, PROVIDER_GROUPS


_ALL_PROVIDERS: list[str] = [p for g in PROVIDER_GROUPS.values() for p in g]


class ModelSelectorWidget(Widget):
    """
    Compact provider pill widget.

    Shows the current provider name. Left/right arrows cycle through
    all known providers. Click opens the Provider Setup screen.

    Example usage in a Screen::

        yield ModelSelectorWidget()
    """

    selected: reactive[str] = reactive("")

    DEFAULT_CSS = """
    ModelSelectorWidget {
        height: 3;
        layout: horizontal;
        align: left middle;
        background: #161b22;
        border: solid #30363d;
        padding: 0 1;
    }

    ModelSelectorWidget Label {
        color: #8b949e;
        width: auto;
        margin-right: 1;
    }

    ModelSelectorWidget #model-name {
        color: #58a6ff;
        text-style: bold;
        width: 1fr;
    }

    ModelSelectorWidget Button {
        min-width: 3;
        height: 1;
        background: #21262d;
        border: none;
        color: #8b949e;
    }
    """

    def __init__(self):
        super().__init__()
        self.cfg = TUIConfig()
        self.selected = self.cfg.selected_provider

    def compose(self) -> ComposeResult:
        with Horizontal():
            yield Label("🤖")
            yield Label(self.selected, id="model-name")
            yield Button("◀", id="btn-prev")
            yield Label("")
            yield Button("CFG", id="btn-open-setup")

    def watch_selected(self, value: str) -> None:
        try:
            self.query_one("#model-name", Label).update(value)
        except Exception:
            pass

    def on_button_pressed(self, event: Button.Pressed) -> None:
        btn_id = event.button.id or ""
        idx = _ALL_PROVIDERS.index(self.selected) if self.selected in _ALL_PROVIDERS else 0

        if btn_id == "btn-prev":
            self.selected = _ALL_PROVIDERS[(idx - 1) % len(_ALL_PROVIDERS)]
            self.cfg.selected_provider = self.selected

        elif btn_id == "btn-next":
            self.selected = _ALL_PROVIDERS[(idx + 1) % len(_ALL_PROVIDERS)]
            self.cfg.selected_provider = self.selected

        elif btn_id == "btn-open-setup":
            self.app.push_screen("setup")
