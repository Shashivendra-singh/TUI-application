"""
tui/screens/chat_screen.py — Main chatbot-style interface (Stitch design).

Matches the Stitch screenshot exactly:
  - Header: [terminal-icon] CodeVigil ... [clock] [gear]
  - Chat log with AI bubbles (avatar + "CodeVigil AI HH:MM" + message)
  - User bubbles right-aligned ("HH:MM Lead Architect" + blue bubble)
  - Code blocks inside bot messages
  - Pill row: [Full Scan] [model ▾]
  - Input bar: [clear] [Type your message or /command...] [↑]
  - Status bar: branch + lint status | tokens + /commands hint
"""

from __future__ import annotations

import threading
from datetime import datetime
from pathlib import Path
from typing import Optional

from rich.text import Text
from textual.app import ComposeResult
from textual.reactive import reactive
from textual.screen import Screen
from textual.widget import Widget
from textual.widgets import Button, Footer, Input, Label, RichLog, Static
from textual.containers import Container, Horizontal, Vertical, ScrollableContainer
from textual.message import Message

from codevigil.tui.config import TUIConfig
from codevigil.tui.overlays import (
    ModelPickerOverlay, TaskPickerOverlay, ReviewConfigOverlay, CostDashboardOverlay,
    _MODELS, _TASK_MODES
)
from codevigil.core.schemas import ReviewConfig

# ── Severity colors ───────────────────────────────────────────────────────────
_SEV_STYLE = {
    "critical": "#f85149",
    "high":     "#e3b341",
    "medium":   "#d29922",
    "low":      "#3fb950",
}


# ── Chat widgets ──────────────────────────────────────────────────────────────

class BotBubble(Widget):
    """
    Left-aligned bot message:
      [⚡] CodeVigil AI  12:45 PM
      ┌──────────────────────────────┐
      │  message content (RichLog)   │
      └──────────────────────────────┘
    """

    DEFAULT_CSS = """
    BotBubble {
        width: 100%;
        height: auto;
        margin-bottom: 1;
        layout: vertical;
    }
    BotBubble .bot-header-row {
        height: 1;
        layout: horizontal;
        padding: 0 0 0 4;
    }
    BotBubble .bot-sender {
        color: #e6edf3;
        text-style: bold;
        width: auto;
    }
    BotBubble .bot-time {
        color: #8b949e;
        width: auto;
        margin-left: 1;
    }
    BotBubble .bot-avatar {
        width: 3;
        height: 3;
        content-align: center middle;
        color: #57a5ff;
        margin-right: 1;
    }
    BotBubble .bot-content-row {
        layout: horizontal;
        height: auto;
    }
    BotBubble .bot-log {
        width: 80%;
        background: #161b22;
        border: solid #30363d;
        padding: 1 2;
        height: auto;
        min-height: 3;
        max-height: 30;
    }
    """

    def __init__(self, timestamp: str = ""):
        super().__init__()
        self._timestamp = timestamp or datetime.now().strftime("%I:%M %p")

    def compose(self) -> ComposeResult:
        with Horizontal(classes="bot-header-row"):
            yield Static("CodeVigil AI", classes="bot-sender")
            yield Static(self._timestamp, classes="bot-time")
        with Horizontal(classes="bot-content-row"):
            yield RichLog(highlight=True, markup=True, wrap=True, classes="bot-log")

    @property
    def log(self) -> RichLog:
        return self.query_one(RichLog)

    def write(self, text) -> None:
        """Write content to the bot message log. Accepts str or Rich Text."""
        self.log.write(text)

    def clear_and_set(self, text: str) -> None:
        """Clear RichLog and set new content. Used for streaming updates."""
        rl = self.log
        rl.clear()
        if text:
            rl.write(text)


class UserBubble(Widget):
    """
    Right-aligned user message:
                         12:46 PM  Lead Architect  [USER]
              ┌──────────────────────────────┐
              │  user message (blue bg)       │
              └──────────────────────────────┘
    """

    DEFAULT_CSS = """
    UserBubble {
        width: 100%;
        height: auto;
        margin-bottom: 1;
        layout: vertical;
    }
    UserBubble .user-header-row {
        width: 100%;
        height: 1;
        content-align: right top;
        padding: 0 1;
    }
    UserBubble .user-text {
        width: 80%;
        background: #57a5ff;
        color: #0d1117;
        padding: 1 2;
        height: auto;
        min-height: 3;
        offset-x: 20%;
        text-style: bold;
    }
    """

    def __init__(self, text: str):
        super().__init__()
        self._text = text
        self._timestamp = datetime.now().strftime("%I:%M %p")

    def compose(self) -> ComposeResult:
        yield Static(
            f"[#8b949e]{self._timestamp}  [bold #e6edf3]Lead Architect[/bold #e6edf3][/#8b949e]",
            classes="user-header-row",
        )
        yield Static(self._text, classes="user-text")


class ThinkingBubble(Widget):
    """Thinking indicator shown while scanning."""

    DEFAULT_CSS = """
    ThinkingBubble {
        width: 100%;
        height: auto;
        margin-bottom: 1;
        layout: vertical;
        display: none;
    }
    ThinkingBubble.-visible {
        display: block;
    }
    ThinkingBubble .think-header {
        height: 1;
        padding: 0 0 0 4;
        color: #e6edf3;
        text-style: bold;
    }
    ThinkingBubble .think-content {
        layout: horizontal;
        height: auto;
    }
    ThinkingBubble .think-avatar {
        width: 3;
        height: 3;
        content-align: center middle;
        color: #57a5ff;
        margin-right: 1;
    }
    ThinkingBubble .think-box {
        width: 65%;
        background: #161b22;
        border: dashed #30363d;
        color: #8b949e;
        height: 3;
        padding: 0 2;
        content-align: left middle;
    }
    """

    def compose(self) -> ComposeResult:
        yield Static("CodeVigil AI", classes="think-header")
        with Horizontal(classes="think-content"):
            yield Static("Analyzing...", classes="think-box")

    def show(self) -> None:
        self.add_class("-visible")

    def hide(self) -> None:
        self.remove_class("-visible")


class ReportCard(Container):
    """Inline report card shown after a scan completes."""

    DEFAULT_CSS = """
    ReportCard {
        width: 80%;
        background: #161b22;
        border: solid #238636;
        border-left: tall #3fb950;
        margin-bottom: 1;
        margin-left: 4;
        padding: 1 2;
        height: auto;
    }
    ReportCard .card-title {
        color: #3fb950;
        text-style: bold;
        height: 1;
        margin-bottom: 1;
    }
    ReportCard .btn-row {
        layout: horizontal;
        height: 3;
        margin-top: 1;
    }
    """

    def __init__(self, findings: list, scan_path: str, report_path: Optional[Path] = None):
        super().__init__()
        self._findings = findings
        self._scan_path = scan_path
        self._report_path = report_path

    def compose(self) -> ComposeResult:
        f = self._findings
        total = len(f)
        counts: dict[str, int] = {}
        for finding in f:
            sev = str(getattr(finding, "severity", "low")).lower()
            counts[sev] = counts.get(sev, 0) + 1

        yield Static("📋  Scan Complete — Report Ready", classes="card-title")
        yield Static(f"[dim]Target:[/dim] {self._scan_path}    [dim]Total findings:[/dim] {total}")

        pill_parts: list[str] = []
        for sev, colour in _SEV_STYLE.items():
            count = counts.get(sev, 0)
            if count:
                pill_parts.append(f"[{colour}]● {sev.upper()} {count}[/{colour}]")
        yield Static("  ".join(pill_parts) if pill_parts else "[green]✅ No findings[/green]")
        yield Static("")

        with Horizontal(classes="btn-row"):
            yield Button("📋 Browse Findings", id="btn-browse",    classes="dl-btn-secondary")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        btn_id = event.button.id or ""
        if btn_id == "btn-browse":
            self.app.push_screen(
                __import__(
                    "codevigil.tui.screens.findings",
                    fromlist=["FindingsBrowserScreen"]
                ).FindingsBrowserScreen(findings=self._findings)
            )


class ProposedActionBubble(Container):
    """Inline confirmation widget for LLM proposed commands."""

    DEFAULT_CSS = """
    ProposedActionBubble {
        width: 80%;
        background: #161b22;
        border: solid #d29922;
        border-left: tall #e3b341;
        margin-bottom: 1;
        margin-left: 4;
        padding: 1 2;
        height: auto;
    }
    ProposedActionBubble .prop-title {
        color: #e3b341;
        text-style: bold;
        height: 1;
        margin-bottom: 1;
    }
    ProposedActionBubble .prop-cmd {
        background: #0d1117;
        color: #57a5ff;
        padding: 1 2;
        border: solid #30363d;
        height: auto;
        margin-bottom: 1;
    }
    ProposedActionBubble .btn-row {
        layout: horizontal;
        height: 3;
    }
    ProposedActionBubble Button {
        margin-right: 1;
    }
    """

    def __init__(self, command: str):
        super().__init__()
        self.command = command

    def compose(self) -> ComposeResult:
        yield Static("▸ Proposed Action", classes="prop-title")
        yield Static(self.command, classes="prop-cmd")
        yield Static("[dim]Press [Enter] to run or [Esc] to cancel.[/dim]", id="prop-hint")
        
        with Horizontal(classes="btn-row"):
            yield Button("Run Command", id="btn-prop-run", variant="success")
            yield Button("Cancel", id="btn-prop-cancel", variant="error")


class RetryableErrorBubble(Widget):
    """
    Displays a user-friendly error with retry button.
    """
    DEFAULT_CSS = '''
    RetryableErrorBubble {
        background: $error 15%;
        border: solid $error;
        padding: 1 2;
        margin: 1 0;
        height: auto;
        layout: vertical;
    }
    RetryableErrorBubble Label {
        color: $text;
        margin-bottom: 1;
    }
    RetryableErrorBubble Button {
    }
    '''

    def __init__(self, message: str, retry_callback=None, **kwargs):
        super().__init__(**kwargs)
        self.message = message
        self.retry_callback = retry_callback

    def compose(self) -> ComposeResult:
        yield Label(f"⚠ {self.message}")
        if self.retry_callback:
            yield Button("↺ Retry", variant="warning", id="retry-btn")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "retry-btn":
            self.remove()
            if self.retry_callback:
                self.retry_callback()


# ── Main Chat Screen ──────────────────────────────────────────────────────────

class ChatScreen(Screen):
    """
    Main chatbot-style interface — matches the Stitch design exactly.

    Layout:
      [terminal] CodeVigil                    [History] [Settings]
      ─────────────────────────────────────────────────────────────
        CodeVigil AI  12:45 PM
        ⚡ [ message bubble ]

                              12:46 PM  Lead Architect
                              [ blue user bubble ]
      ─────────────────────────────────────────────────────────────
      [🔍 Full Scan]  [🧠 Claude-3.5-Sonnet ▾]
      [🗑] [ Type your message or /command... ] [↑]
      ─────────────────────────────────────────────────────────────
      ◇ main branch  ✓ Linting passed     Tokens: 0/128k  ⌨ Press / for commands
    """

    CSS_PATH = "../chat.tcss"

    BINDINGS = [
        ("escape",  "cancel_or_quit", "Cancel / Quit"),
        ("ctrl+n",  "new_chat",   "New Chat"),
        ("ctrl+p",  "open_setup", "Provider Setup"),
    ]

    # ── Custom message for thread -> main thread communication ────────
    class ChatTokenUpdate(Message):
        """Sent from the background thread to update the chat bubble."""
        def __init__(self, bubble_id: int, text: str, done: bool = False) -> None:
            super().__init__()
            self.bubble_id = bubble_id
            self.text = text
            self.done = done

    def __init__(self):
        super().__init__()
        self.cfg = TUIConfig()
        self._current_model_label = self._model_label(self.cfg.selected_provider)
        self._current_task_label  = "Full Scan"
        self._current_task_id     = "full_scan"
        self.active_review_config = ReviewConfig()
        self._typing              = False
        self._current_bot_bubble: Optional[BotBubble] = None
        self._last_findings: list = []
        self._cancel_event = threading.Event()
        self._active_provider = None
        self._token_timer = None
        self._chat_thread_lock = threading.Lock()
        # Shared state for polling-based chat updates
        self._chat_output = ""
        self._chat_done = False
        self._chat_bubble: Optional[BotBubble] = None
        self._chat_poll_timer = None
        self._local_chat_tokens = 0
        self._pending_command: Optional[str] = None
        self._proposed_bubble: Optional[Widget] = None
        from codevigil.core.cost_monitor import CostMonitor
        self.cost_monitor = CostMonitor()
        from codevigil.core.session import SessionManager
        db_dir = Path.home() / ".codevigil"
        db_dir.mkdir(parents=True, exist_ok=True)
        self._session = SessionManager(db_path=str(db_dir / "tui_history.db"))
        self._session_id = self._session.get_or_create_session_id()

    # ── Error Mapping ─────────────────────────────────────────────────────────

    ERROR_MESSAGES = {
        "rate_limit":    "API rate limit hit. Wait 30s and retry.",
        "api_key":       "API key invalid. Check Settings → API Keys.",
        "timeout":       "Scan timed out. Try --diff mode for faster scan.",
        "network":       "Network error. Check your connection.",
        "cost_exceeded": "Scan paused: cost limit reached. Raise --max-cost.",
        "exit_2":        "LLM provider rate limited (exit 2). Retry in 60s.",
        "exit_3":        "LLM provider error (exit 3). Try different provider.",
        "exit_4":        "Cost threshold exceeded (exit 4). Raise limit.",
        "exit_5":        "Scan timed out (exit 5). Raise limit with --max-time.",
        "exit_6":        "Partial scan (exit 6). Some agents failed.",
    }

    def _get_friendly_error(self, error_str: str) -> str:
        err = error_str.lower()
        for key, msg in self.ERROR_MESSAGES.items():
            if key in err:
                return msg
        return f"Unexpected error: {error_str}"

    # ── Compose ───────────────────────────────────────────────────────────────

    def compose(self) -> ComposeResult:
        with Vertical(id="main-layout"):

            # ── Custom Header ─────────────────────────────
            with Horizontal(id="app-header"):
                with Horizontal(id="header-left"):
                    yield Static("⬡", id="header-icon")
                    yield Static("CodeVigil", id="header-title")
                with Horizontal(id="header-right"):
                    yield Button("◷", id="btn-history", classes="header-icon-btn")
                    yield Button("CFG", id="btn-settings", classes="header-icon-btn")

            # ── Chat log ──────────────────────────────────
            with ScrollableContainer(id="chat-log"):
                yield Static(
                    "[dim]👋 Welcome to CodeVigil! Type a path to scan, a GitHub URL, "
                    "or ask anything about the codebase.[/dim]",
                    id="welcome-msg",
                )
                yield ThinkingBubble(id="thinking-bubble")

            # ── Pill row ──────────────────────────────────
            with Horizontal(id="pill-row"):
                yield Button(
                    f"🔍 {self._current_task_label}",
                    id="btn-task-pill",
                    classes="action-pill",
                )
                yield Button(
                    f"🧠 {self._current_model_label} ▾",
                    id="btn-model-pill",
                    classes="action-pill",
                )
                yield Button(
                    "⚙️ Review Config",
                    id="btn-review-config",
                    classes="action-pill",
                )

            # ── Input bar ─────────────────────────────────
            with Horizontal(id="input-bar"):
                yield Button("🗑", id="clear-btn")
                yield Input(
                    placeholder="Type your message or /command…",
                    id="chat-input",
                )
                yield Button("Send", id="send-btn")
                yield Button("Stop", id="btn-stop")

            # ── Status bar ────────────────────────────────
            with Horizontal(id="status-bar"):
                with Horizontal(id="status-left"):
                    yield Static("◇ main branch", id="status-branch")
                    yield Static("✓ Linting passed", id="status-lint")
                    yield Static("Style: balanced", id="status-style")
                with Horizontal(id="status-right"):
                    yield Button("📊 Dashboard", id="btn-cost-dashboard", classes="status-btn")
                    yield Static("Spend: $0.00", id="status-spend")
                    yield Static("Tokens: 0 / 128k", id="status-tokens")
                    yield Static("⌨ Press / for commands", id="status-hint")


        # Overlays OUTSIDE main-layout so they float over content
        # Now generated via push_screen() on click


    # ── Lifecycle ──────────────────────────────────────────────────────────────

    def on_mount(self) -> None:
        self.query_one("#chat-input", Input).focus()
        # Detect git branch
        self._detect_git_branch()
        # Load history
        self._load_chat_history()

    def _load_chat_history(self) -> None:
        """Loads previous messages from DB on startup."""
        try:
            messages = self._session.get_messages(self._session_id, limit=50)
            for msg in messages:
                if msg["role"] == "user":
                    self._add_user_msg(msg["content"], persist=False)
                elif msg["role"] == "assistant":
                    self._add_bot_msg(msg["content"], persist=False)
                elif msg["role"] == "system":
                    self._add_system_msg(msg["content"], persist=False)
        except Exception:
            self._add_system_msg("Could not load chat history.", persist=False)


    # ── Input events ───────────────────────────────────────────────────────────

    def on_input_submitted(self, event: Input.Submitted) -> None:
        if event.input.id != "chat-input":
            return
        text = event.value.strip()
        if not text:
            # If user presses Enter with empty input but has a command pending
            if getattr(self, "_pending_command", None):
                self._execute_proposed_command()
            return

        # If user types something new, cancel any pending command
        if getattr(self, "_pending_command", None):
            self._cancel_proposed_command()

        event.input.value = ""
        self._handle_message(text)

    def on_button_pressed(self, event: Button.Pressed) -> None:
        btn_id = event.button.id or ""

        if btn_id == "send-btn":
            inp = self.query_one("#chat-input", Input)
            text = inp.value.strip()
            if text:
                inp.value = ""
                self._handle_message(text)

        elif btn_id == "btn-model-pill":
            self.app.push_screen(ModelPickerOverlay(id="model-picker"), self.on_model_picker_overlay_dismiss)

        elif btn_id == "btn-task-pill":
            self.app.push_screen(TaskPickerOverlay(id="task-picker"), self.on_task_picker_overlay_dismiss)

        elif btn_id == "clear-btn":
            self.action_new_chat()

        elif btn_id == "btn-review-config":
            self.app.push_screen(ReviewConfigOverlay(id="review-config"), self.on_review_config_overlay_dismiss)

        elif btn_id in ("btn-history",):
            self.app.notify("History modal showing ~/.local/state/codevigil/sessions/ coming soon.")

        elif btn_id in ("btn-settings",):
            self.app.push_screen("setup")

        elif btn_id == "btn-stop":
            self._cancel_scan()
        
        elif btn_id == "btn-cost-dashboard":
            self.app.push_screen(CostDashboardOverlay())

        elif btn_id == "btn-prop-run":
            self._execute_proposed_command()
            
        elif btn_id == "btn-prop-cancel":
            self._cancel_proposed_command()

    # ── Picker messages ────────────────────────────────────────────────────────

    def update_status_bar(self, text: str):
        self.query_one("#status-hint", Static).update(text)

    def on_model_picker_overlay_dismiss(self, result):
        if result:
            from codevigil.providers.factory import ProviderFactory
            self.current_provider = result.provider
            ProviderFactory.set_active(result.provider)
            self.update_status_bar(f"Model: {result.provider}")
            
            # Update the pill label
            label = next((m["label"] for m in _MODELS if m["id"] == result.provider), result.provider)
            self._current_model_label = label
            self.query_one("#btn-model-pill", Button).label = f"🧠 {label} ▾"
            self._add_system_msg(f"Model switched to **{label}**")

    def on_task_picker_overlay_dismiss(self, result):
        if result:
            self.scan_mode = result.mode
            self.update_status_bar(f"Mode: {result.mode}")
            
            # Update the pill label
            label = next((t["label"] for t in _TASK_MODES if t["id"] == result.mode), result.mode)
            self._current_task_id = result.mode
            self._current_task_label = label
            self.query_one("#btn-task-pill", Button).label = f"🔍 {label}"
            self._add_system_msg(f"Mode: **{label}**")

    def on_review_config_overlay_dismiss(self, result):
        if result is not None:
            self.active_review_config = result.config
            try:
                self.query_one("#status-style", Static).update(
                    f"Style: {result.config.style}"
                )
            except Exception:
                pass

    # ── Actions ────────────────────────────────────────────────────────────────

    def action_new_chat(self) -> None:
        self._cancel_scan()
        log = self.query_one("#chat-log", ScrollableContainer)
        # Remove everything EXCEPT the ThinkingBubble to avoid DuplicateIds
        thinking = self.query_one("#thinking-bubble", ThinkingBubble)
        for child in list(log.children):
            if child.id != "thinking-bubble":
                child.remove()
        thinking.hide()
        self._current_bot_bubble = None
        self._last_findings = []
        # Clear local chat memory
        try:
            from codevigil.tui.local_chat import LocalChatEngine
            LocalChatEngine.get_instance().clear_history()
        except Exception:
            pass

    def action_open_setup(self) -> None:
        self.app.push_screen("setup")

    def action_cancel_or_quit(self) -> None:
        """If there's a pending command, Escape cancels it. Otherwise, it quits."""
        if getattr(self, "_pending_command", None):
            self._cancel_proposed_command()
        else:
            self.app.exit()
    # ── Message routing ────────────────────────────────────────────────────────

    def _handle_message(self, text: str) -> None:
        self._add_user_msg(text)

        # Layer 1: Deterministic Guard — zero hallucination 
        try:
            from codevigil.tui.response_guard import ResponseGuard
            guard = ResponseGuard()
            guarded = guard.intercept(text)
            if guarded:
                self._add_bot_msg(guarded)
                return
        except ImportError:
            pass

        # Layer 2: Direct commands (e.g. from _execute_proposed_command or typed by user starting with /)
        if text.startswith("/"):
            cmd = text[1:].split()
            action = cmd[0].lower()
            args = cmd[1:]
            
            if action in ("scan", "scan_repo"):
                path = args[0] if args else "."
                self._start_scan(path, self._current_task_id)
            elif action == "pr_review":
                path = args[0] if args else "."
                self._start_scan(path, "pr_review")
            elif action == "triage":
                path = args[0] if args else "."
                self._start_triage(path)
            elif action == "verify":
                path = args[0] if args else "requirements.md"
                self._start_verify(path)
            elif action == "report":
                session = args[0] if args else "codevigil_session.db"
                self._start_report(session)
            elif action == "setup":
                self.app.push_screen("setup")
            elif action == "help":
                try:
                    from codevigil.tui.intent_router import HELP_TEXT
                    self._add_bot_msg(HELP_TEXT)
                except:
                    self._add_bot_msg("Help module unavailable.")
            elif action == "quit":
                self.app.exit()
            else:
                self._add_system_msg(f"Unknown command: {action}")
            return

        # Default fallback to LLM
        self._start_local_chat(text)

    # ── Local Chat ─────────────────────────────────────────────────────────────

    def _start_local_chat(self, text: str) -> None:
        """Start a local chat in a background thread with polling-based UI updates."""
        if not self._chat_thread_lock.acquire(blocking=False):
            self._add_system_msg("Please wait for the current chat to finish.")
            return

        self._cancel_event.clear()
        self._set_typing(True, show_thinking=False)
        bubble = self._new_bot_bubble()

        # Shared state between thread and timer
        self._chat_output = "⏳ Loading AI model..."
        self._chat_done = False
        self._chat_bubble = bubble

        # Start polling timer (runs on main thread, guaranteed to work)
        self._chat_poll_timer = self.set_interval(0.2, self._poll_chat_output)

        thread = threading.Thread(
            target=self._run_local_chat_thread,
            args=(text,),
            daemon=True,
        )
        thread.start()

    def _poll_chat_output(self) -> None:
        """Timer callback (main thread): read shared _chat_output and update bubble."""
        bubble = getattr(self, '_chat_bubble', None)
        if bubble is None:
            return
        
        text = self._chat_output
        try:
            if bubble.is_mounted:
                bubble.clear_and_set(text)
                self._scroll_bottom()
            # Estimate token count (~4 chars per token)
            self._local_chat_tokens = max(1, len(text) // 4) if text else 0
            self._update_tokens()
        except Exception:
            pass

        # If thread is done, stop polling and clean up
        if self._chat_done:
            if self._chat_poll_timer:
                self._chat_poll_timer.stop()
                self._chat_poll_timer = None
            self._set_typing(False)
            self._chat_thread_lock.release()
            
            # Strict Command Interception
            final_text = self._chat_output.strip()
            if final_text.startswith("COMMAND:\n"):
                cmd_raw = final_text.split("COMMAND:\n", 1)[1].strip()
                cmd_parts = cmd_raw.split()
                action = cmd_parts[0] if cmd_parts else ""
                
                # Whitelist validation
                if action in ["scan", "review", "setup", "help", "analyze", "plugins", "report", "triage", "verify"]:
                    if self._chat_bubble and self._chat_bubble.is_mounted:
                        # Remove the raw LLM output bubble
                        self._chat_bubble.remove()
                    self._propose_command(cmd_raw)
            
            self._chat_bubble = None

    def _propose_command(self, cmd: str) -> None:
        """Display the confirmation UI for a validated LLM command."""
        self._pending_command = cmd
        log = self.query_one("#chat-log", ScrollableContainer)
        thinking = self.query_one("#thinking-bubble", ThinkingBubble)
        
        self._proposed_bubble = ProposedActionBubble(cmd)
        log.mount(self._proposed_bubble, before=thinking)
        self._scroll_bottom()

    def _execute_proposed_command(self) -> None:
        """User pressed Enter or Run to accept the AI suggestion."""
        if not self._pending_command:
            return
        cmd = self._pending_command
        self._cancel_proposed_command(remove_ui=True)
        # Pass directly back into the router logic
        self._handle_message(f"/{cmd}")

    def _cancel_proposed_command(self, remove_ui: bool = True) -> None:
        """User pressed Esc or Cancel to reject the AI suggestion."""
        self._pending_command = None
        if remove_ui and self._proposed_bubble:
            if self._proposed_bubble.is_mounted:
                self._proposed_bubble.remove()
            self._proposed_bubble = None

    def _run_local_chat_thread(self, prompt: str) -> None:
        """Background thread: run subprocess, write results to self._chat_output.
        
        Does NOT call call_from_thread. Only writes to shared strings.
        The polling timer on the main thread reads these and updates the UI.
        """
        import subprocess
        import sys

        try:
            worker_script = str(Path(__file__).parent.parent / "chat_worker.py")
            python_exe = sys.executable

            proc = subprocess.Popen(
                [python_exe, worker_script, prompt],
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                text=True,
                bufsize=0,
                cwd=str(Path(__file__).resolve().parent.parent.parent),
            )

            accumulated = ""
            model_ready = False

            while True:
                if self._cancel_event.is_set():
                    proc.kill()
                    self._chat_output = accumulated + "\n\n⚠️ Cancelled."
                    return

                char = proc.stdout.read(1)
                if not char:
                    break

                accumulated += char

                if not model_ready:
                    if accumulated.strip() == "MODEL_READY":
                        model_ready = True
                        accumulated = ""
                        self._chat_output = ""
                        continue
                else:
                    display = accumulated.rstrip()
                    if display.endswith("DONE"):
                        display = display[:-4].rstrip()
                    self._chat_output = display

            # Final cleanup
            final = accumulated.strip()
            if final.endswith("DONE"):
                final = final[:-4].strip()
            if final:
                self._chat_output = final

            proc.wait()

        except Exception as exc:
            self._chat_output = f"❌ Error: {exc}"
        finally:
            self._chat_done = True

    # ── Scan runner ────────────────────────────────────────────────────────────

    def _start_scan(self, scan_path: str, mode: str) -> None:
        if self._typing:
            self._add_system_msg("A scan is already running. Please wait.")
            return
        provider = self.cfg.selected_provider
        if not self.cfg.has_api_key(provider):
            self._add_bot_msg(
                f"It looks like you haven't set an API key for **{self._current_model_label}**.\n\n"
                f"Press **CFG** to open Settings and add your key.\n"
                f"Alternatively, choose a different model."
            )
            return
        self._cancel_event.clear()
        self._set_typing(True)
        bubble = self._new_bot_bubble()
        thread = threading.Thread(
            target=self._run_scan,
            args=(scan_path, provider, bubble, mode),
            daemon=True,
        )
        thread.start()

    def _run_scan(self, scan_path: str, provider: str, bubble: BotBubble, mode: str = "full_scan") -> None:
        def log(text: str) -> None:
            if bubble.is_mounted:
                self.call_from_thread(bubble.write, text)
            
        log(f"🔍  Scanning **{scan_path}** with **{self._current_model_label}**…\n")
        try:
            if self._cancel_event.is_set():
                log("\n[yellow]⚠️  Scan cancelled.[/yellow]")
                return

            from codevigil.providers.factory import ProviderFactory
            from codevigil.core.orchestrator import CodeVigilOrchestrator
            from codevigil.core.session import SessionManager
            
            # --- CLI Stream Capture ---
            import sys
            import rich.console
            from rich.text import Text
            
            class TextualUIFile:
                def __init__(self, bb, sc):
                    self.bubble = bb
                    self.screen = sc
                
                def write(self, string: str):
                    if string.strip() or string == "\n":
                        if self.bubble.is_mounted:
                            self.screen.call_from_thread(self.bubble.write, Text.from_ansi(string))
                
                def flush(self):
                    pass
                
                def isatty(self):
                    return True
            
            ui_console = rich.console.Console(
                file=TextualUIFile(bubble, self),
                force_terminal=True,
                color_system="standard",
                width=80,
                soft_wrap=True
            )
            
            for mod_name, mod in list(sys.modules.items()):
                if mod_name.startswith("codevigil."):
                    if hasattr(mod, "console"):
                        mod.console = ui_console
            # --------------------------

            if mode == "pr_review":
                from codevigil.plugins.pr_reviewer.orchestrator import PROrchestrator, ReviewConfig
                import os
                
                repo_val = scan_path.replace("https://github.com/", "")
                repo_name = repo_val.split("/pull/")[0] if "/pull/" in repo_val else repo_val
                pr_num_str = repo_val.split("/pull/")[-1].split("/")[0] if "/pull/" in repo_val else "0"
                pr_num = int(pr_num_str) if pr_num_str.isdigit() else 0
                
                config = ReviewConfig(
                    token=os.environ.get("GITHUB_TOKEN", ""),
                    repo_name=repo_name,
                    pr_number=pr_num,
                    ai_provider=provider,
                    dry_run=True, # TUI mode
                )
                orch = PROrchestrator(config)
                
                if self._cancel_event.is_set():
                    log("\n[yellow]⚠️  Scan cancelled.[/yellow]")
                    return

                import asyncio
                result = asyncio.run(asyncio.to_thread(orch.run))
                findings = getattr(result, "findings", [])

            else:
                prov    = ProviderFactory.create(provider)
                self._active_provider = prov
                session = SessionManager()

                orch = CodeVigilOrchestrator(
                    target_path=scan_path,
                    provider_name=provider,
                )
                orch.session = session
                orch.provider = prov

                if self._cancel_event.is_set():
                    log("\n[yellow]⚠️  Scan cancelled.[/yellow]")
                    return

                import asyncio
                result = asyncio.run(orch.run_scan(review_config=self.active_review_config))
                findings = getattr(result, "findings_all", [])

            if self._cancel_event.is_set():
                log("\n[yellow]⚠️  Scan cancelled after completion.[/yellow]")
                return

            self._last_findings = findings
            
            from codevigil.tui.tui_output_renderer import format_scan_result, render_to_chat
            rendered = render_to_chat(format_scan_result(result))
            self.call_from_thread(bubble.clear_and_set, rendered)

        except Exception as exc:
            if self._cancel_event.is_set():
                log(f"\n[yellow]⚠️  Scan cancelled.[/yellow]")
            else:
                err_msg = self._get_friendly_error(str(exc))
                log(f"\n[bold red]❌  Scan failed:[/bold red] {err_msg}")
                
                # Mount retry bubble
                def retry():
                    self._start_scan(scan_path, mode)
                
                self.call_from_thread(self._mount_retry_bubble, err_msg, retry)
        finally:
            self.call_from_thread(self._set_typing, False)

    def _start_triage(self, path: str) -> None:
        self._set_typing(True)
        bubble = self._new_bot_bubble()
        thread = threading.Thread(target=self._run_triage, args=(path, bubble), daemon=True)
        thread.start()

    def _run_triage(self, path: str, bubble: BotBubble) -> None:
        try:
            from codevigil.core.orchestrator import CodeVigilOrchestrator
            orch = CodeVigilOrchestrator(target_path=path)
            triage_result = orch.run_triage(path)
            from codevigil.tui.tui_output_renderer import format_triage_result, render_to_chat
            rendered = render_to_chat(format_triage_result(triage_result))
            self.call_from_thread(bubble.clear_and_set, rendered)
        except Exception as e:
            self.call_from_thread(bubble.clear_and_set, f"❌ [red]Triage failed:[/red] {e}")
        finally:
            self.call_from_thread(self._set_typing, False)

    def _start_verify(self, brd_file: str) -> None:
        self._set_typing(True)
        bubble = self._new_bot_bubble()
        thread = threading.Thread(target=self._run_verify, args=(brd_file, bubble), daemon=True)
        thread.start()

    def _run_verify(self, brd_file: str, bubble: BotBubble) -> None:
        try:
            from codevigil.core.orchestrator import CodeVigilOrchestrator
            orch = CodeVigilOrchestrator(target_path=".", provider_name=self.cfg.selected_provider)
            verify_result = orch.run_verify(brd_file)
            from codevigil.tui.tui_output_renderer import format_verify_result, render_to_chat
            rendered = render_to_chat(format_verify_result(verify_result))
            self.call_from_thread(bubble.clear_and_set, rendered)
        except Exception as e:
            self.call_from_thread(bubble.clear_and_set, f"❌ [red]Verify failed:[/red] {e}")
        finally:
            self.call_from_thread(self._set_typing, False)

    def _start_report(self, session_id: str) -> None:
        self._set_typing(True)
        bubble = self._new_bot_bubble()
        thread = threading.Thread(target=self._run_report, args=(session_id, bubble), daemon=True)
        thread.start()

    def _run_report(self, session: str, bubble: BotBubble) -> None:
        try:
            from codevigil.core.orchestrator import CodeVigilOrchestrator
            orch = CodeVigilOrchestrator(target_path=".")
            report_result = orch.generate_report(session)
            from codevigil.tui.tui_output_renderer import format_report_result, render_to_chat
            rendered = render_to_chat(format_report_result(report_result))
            self.call_from_thread(bubble.clear_and_set, rendered)
        except Exception as e:
            self.call_from_thread(bubble.clear_and_set, f"❌ [red]Report failed:[/red] {e}")
        finally:
            self.call_from_thread(self._set_typing, False)

    def _cancel_scan(self) -> None:
        """Cancel the running scan or chat."""
        if self._typing:
            self._cancel_event.set()
            self._add_system_msg("⏹ Operation cancelled.")
            self._set_typing(False)

    # ── Chat log helpers ───────────────────────────────────────────────────────

    def _add_user_msg(self, text: str, persist: bool = True) -> None:
        log = self.query_one("#chat-log", ScrollableContainer)
        bubble = UserBubble(text)
        thinking = self.query_one("#thinking-bubble", ThinkingBubble)
        log.mount(bubble, before=thinking)
        self._scroll_bottom()
        if persist:
            try:
                self._session.append_message(self._session_id, "user", text)
            except: pass

    def _add_bot_msg(self, text: str, persist: bool = True) -> None:
        log = self.query_one("#chat-log", ScrollableContainer)
        bubble = BotBubble()
        thinking = self.query_one("#thinking-bubble", ThinkingBubble)
        log.mount(bubble, before=thinking)
        bubble.write(text)
        self._scroll_bottom()
        if persist:
            try:
                self._session.append_message(self._session_id, "assistant", text)
            except: pass

    def _add_system_msg(self, text: str, persist: bool = True) -> None:
        log = self.query_one("#chat-log", ScrollableContainer)
        thinking = self.query_one("#thinking-bubble", ThinkingBubble)
        log.mount(Static(f"[dim]▸ {text}[/dim]"), before=thinking)
        self._scroll_bottom()
        if persist:
            try:
                self._session.append_message(self._session_id, "system", text)
            except: pass

    def _mount_retry_bubble(self, message: str, retry_callback) -> None:
        log = self.query_one("#chat-log", ScrollableContainer)
        thinking = self.query_one("#thinking-bubble", ThinkingBubble)
        bubble = RetryableErrorBubble(message, retry_callback)
        log.mount(bubble, before=thinking)
        self._scroll_bottom()

    def _new_bot_bubble(self) -> BotBubble:
        log = self.query_one("#chat-log", ScrollableContainer)
        bubble = BotBubble()
        thinking = self.query_one("#thinking-bubble", ThinkingBubble)
        log.mount(bubble, before=thinking)
        self._current_bot_bubble = bubble
        self._scroll_bottom()
        return bubble

    def _mount_report_card(self, findings: list, scan_path: str) -> None:
        log = self.query_one("#chat-log", ScrollableContainer)
        card = ReportCard(findings=findings, scan_path=scan_path)
        thinking = self.query_one("#thinking-bubble", ThinkingBubble)
        log.mount(card, before=thinking)
        self._scroll_bottom()

    def _scroll_bottom(self) -> None:
        self.query_one("#chat-log", ScrollableContainer).scroll_end(animate=False)

    def _set_typing(self, active: bool, show_thinking: bool = True) -> None:
        self._typing = active
        bubble = self.query_one("#thinking-bubble", ThinkingBubble)
        send_btn = self.query_one("#send-btn", Button)
        stop_btn = self.query_one("#btn-stop", Button)
        if active:
            if show_thinking:
                bubble.show()
            send_btn.display = False
            stop_btn.display = True
            # Start token polling timer
            if self._token_timer is None:
                self._token_timer = self.set_interval(1.0, self._update_tokens)
        else:
            bubble.hide()
            send_btn.display = True
            stop_btn.display = False
            # Stop token polling timer
            if self._token_timer is not None:
                self._token_timer.stop()
                self._token_timer = None
            # Final token update
            self._update_tokens()

        self._scroll_bottom()

    def _update_tokens(self) -> None:
        """Poll the active provider for token usage and update the status bar."""
        total = 0
        if self._active_provider:
            in_tokens = getattr(self._active_provider, "total_input_tokens", 0)
            out_tokens = getattr(self._active_provider, "total_output_tokens", 0)
            total = in_tokens + out_tokens
        else:
            # For local chat, estimate tokens from output length
            total = self._local_chat_tokens
        
        # Format explicitly as e.g. "1.2k" or raw number if small
        if total >= 1000:
            formatted = f"{total / 1000:.1f}k"
        else:
            formatted = str(total)
            
        try:
            report = self.cost_monitor.get_daily_report(days=1)
            self.query_one("#status-spend", Static).update(f"Spend: ${report['total_cost_usd']:.2f}")
            self.query_one("#status-tokens", Static).update(f"Tokens: {formatted} / 128k")
        except Exception:
            pass

    def _detect_git_branch(self) -> None:
        """Detect the current git branch and update the status bar."""
        import subprocess
        try:
            result = subprocess.run(
                ["git", "rev-parse", "--abbrev-ref", "HEAD"],
                capture_output=True, text=True, timeout=3,
                cwd=str(Path.cwd()),
            )
            branch = result.stdout.strip() if result.returncode == 0 else "unknown"
        except Exception:
            branch = "unknown"
        
        try:
            self.query_one("#status-branch", Static).update(f"◇ {branch} branch")
        except Exception:
            pass

    # ── Helpers ────────────────────────────────────────────────────────────────

    @staticmethod
    def _model_label(model_id: str) -> str:
        for m in _MODELS:
            if m["id"] == model_id:
                return m["label"]
        return model_id
