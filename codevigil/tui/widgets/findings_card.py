"""
tui/widgets/findings_card.py — Compact single-finding card widget.

Renders one Finding as a styled card with:
  - Severity badge (colour-coded)
  - File path + line
  - Short message (truncated)
  - Expandable detail on click

Used in the HomeScreen "recent findings" quick summary panel and
in the FindingsBrowserScreen detail overlay.
"""

from __future__ import annotations

from textual.app import ComposeResult
from textual.reactive import reactive
from textual.widget import Widget
from textual.widgets import Label, Static
from textual.containers import Horizontal, Vertical

_SEV_STYLES = {
    "critical":      ("#f85149", "🔴 CRITICAL"),
    "high":          ("#e3b341", "🟠 HIGH"),
    "medium":        ("#d29922", "🟡 MEDIUM"),
    "low":           ("#3fb950", "🟢 LOW"),
    "informational": ("#8b949e", "⚪ INFO"),
}


class FindingCard(Widget):
    """
    Compact finding card.

    Parameters
    ----------
    finding : object
        Any object with ``severity``, ``file_path`` (or ``file``),
        ``line``, ``title`` (or ``message``), and optionally
        ``description`` and ``suggestion`` attributes.
    expanded : bool
        Whether to show full description on mount.
    """

    expanded: reactive[bool] = reactive(False)

    DEFAULT_CSS = """
    FindingCard {
        background: #161b22;
        border: solid #30363d;
        padding: 0 1;
        margin-bottom: 1;
        height: auto;
    }

    FindingCard:hover {
        border: solid #58a6ff;
    }

    FindingCard.-expanded {
        border: solid #58a6ff;
        background: #1c2128;
    }

    FindingCard #sev-badge {
        width: 14;
        text-style: bold;
    }

    FindingCard #location {
        color: #8b949e;
        width: 1fr;
    }

    FindingCard #summary {
        color: #e6edf3;
        height: 1;
    }

    FindingCard #detail {
        color: #8b949e;
        display: none;
        padding-top: 1;
    }

    FindingCard.-expanded #detail {
        display: block;
    }
    """

    def __init__(self, finding, expanded: bool = False):
        super().__init__()
        self._f = finding
        self.expanded = expanded

    def compose(self) -> ComposeResult:
        f = self._f
        sev = str(getattr(f, "severity", "low")).lower()
        colour, badge = _SEV_STYLES.get(sev, ("#e6edf3", sev.upper()))

        file_path = str(getattr(f, "file_path", getattr(f, "file", "?")))
        line = str(getattr(f, "line", "?"))
        title = str(getattr(f, "title", getattr(f, "message", "?")))
        desc = str(getattr(f, "description", ""))
        suggest = str(getattr(f, "suggestion", ""))

        with Vertical():
            with Horizontal():
                yield Static(f"[{colour}]{badge}[/{colour}]", id="sev-badge")
                yield Static(f"{file_path}:{line}", id="location")

            yield Static(title, id="summary")

            detail_parts: list[str] = []
            if desc:
                detail_parts.append(f"[bold]Description:[/bold] {desc}")
            if suggest:
                detail_parts.append(f"[bold cyan]Suggestion:[/bold cyan]  {suggest}")
            yield Static("\n".join(detail_parts), id="detail")

    def on_click(self) -> None:
        self.expanded = not self.expanded

    def watch_expanded(self, value: bool) -> None:
        if value:
            self.add_class("-expanded")
        else:
            self.remove_class("-expanded")
        try:
            self.query_one("#detail", Static).display = value
        except Exception:
            pass
