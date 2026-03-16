"""
tui/widgets/progress_panel.py — Scan progress panel widget.

A self-contained widget that shows:
  - Current phase name
  - Progress bar (0–100)
  - Elapsed time
  - Last log line

Designed to be embedded in HomeScreen or ScanScreen.
"""

from __future__ import annotations

import time

from textual.app import ComposeResult
from textual.reactive import reactive
from textual.widget import Widget
from textual.widgets import Label, ProgressBar, Static
from textual.containers import Vertical


class ScanProgressPanel(Widget):
    """
    Compact scan progress display.

    Call :meth:`update_progress` from the background thread via
    ``self.app.call_from_thread(panel.update_progress, ...)``.
    """

    DEFAULT_CSS = """
    ScanProgressPanel {
        height: 6;
        background: #161b22;
        border: solid #30363d;
        padding: 0 1;
        display: none;
    }

    ScanProgressPanel.-active {
        display: block;
    }

    ScanProgressPanel #phase-label {
        color: #58a6ff;
        text-style: bold;
        height: 1;
    }

    ScanProgressPanel #log-line {
        color: #8b949e;
        height: 1;
    }

    ScanProgressPanel #elapsed-label {
        color: #8b949e;
        height: 1;
        content-align: right middle;
    }
    """

    progress: reactive[int] = reactive(0)
    phase: reactive[str] = reactive("Idle")

    def __init__(self):
        super().__init__()
        self._start_time: float | None = None

    def compose(self) -> ComposeResult:
        with Vertical():
            yield Static("", id="phase-label")
            yield ProgressBar(id="progress-bar", show_eta=False, show_percentage=True)
            yield Static("", id="log-line")
            yield Static("", id="elapsed-label")

    def watch_phase(self, value: str) -> None:
        try:
            self.query_one("#phase-label", Static).update(f"⏳  {value}")
        except Exception:
            pass

    def watch_progress(self, value: int) -> None:
        try:
            bar = self.query_one("#progress-bar", ProgressBar)
            bar.update(total=100, progress=value)
        except Exception:
            pass

    def update_progress(self, phase: str, pct: int, log: str = "") -> None:
        """Update the panel. Safe to call from any thread via call_from_thread."""
        if self._start_time is None:
            self._start_time = time.time()
            self.add_class("-active")

        self.phase = phase
        self.progress = pct

        if log:
            try:
                self.query_one("#log-line", Static).update(f"↳ {log}")
            except Exception:
                pass

        elapsed = time.time() - self._start_time
        try:
            self.query_one("#elapsed-label", Static).update(f"⏱ {elapsed:.1f}s")
        except Exception:
            pass

    def reset(self) -> None:
        """Reset to idle state (hide the panel)."""
        self._start_time = None
        self.phase = "Idle"
        self.progress = 0
        self.remove_class("-active")
