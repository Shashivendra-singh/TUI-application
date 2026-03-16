"""
tui/app.py — Main CodeVigil Textual Application.

Launched by `codevigil` (no arguments). The primary interface is
ChatScreen — a chatbot-style shell with model picker, task mode,
and streaming scan output with inline report cards.
"""

from __future__ import annotations

from textual.app import App, ComposeResult
from textual.binding import Binding

from codevigil.tui.config import TUIConfig
from codevigil.tui.screens.chat_screen import ChatScreen
from codevigil.tui.screens.setup import ProviderSetupScreen
from codevigil.tui.screens.onboard import OnboardScreen
from codevigil.tui.screens.findings import FindingsBrowserScreen


class CodeVigilApp(App):
    """
    CodeVigil TUI — chatbot-style code review shell.

    Main interface: ChatScreen (streaming chat, model picker, task mode, report cards).
    """

    TITLE = "CodeVigil — AI Code Reviewer"
    SUB_TITLE = "v0.1"

    BINDINGS = [
        Binding("ctrl+q", "quit",              "Quit"),
        Binding("ctrl+p", "push_screen('setup')", "Provider Setup"),
    ]

    SCREENS = {
        "chat":  ChatScreen,
        "setup": ProviderSetupScreen,
    }

    def on_mount(self) -> None:
        cfg = TUIConfig()
        self.push_screen("chat")

        # First-run: show onboarding overlay if no API key configured
        if not cfg.has_api_key(cfg.selected_provider):
            self.push_screen(OnboardScreen())

    def show_findings(self, findings: list) -> None:
        """Push the findings browser — callable from any screen."""
        self.push_screen(FindingsBrowserScreen(findings=findings))


def launch() -> None:
    """Entry point called from cli.py when `codevigil` is run with no args."""
    app = CodeVigilApp()
    app.run()
