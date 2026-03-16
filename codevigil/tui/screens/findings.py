"""
tui/screens/findings.py — Findings Browser Screen.

A full-screen, filterable, sortable table of all findings from the
last scan. Supports:
  - Filtering by severity (All / Critical / High / Medium / Low)
  - Sorting by file, line, severity, or confidence
  - Detail panel showing full description + suggestion
  - Export actions
"""

from __future__ import annotations

from textual.app import ComposeResult
from textual.screen import Screen
from textual.widgets import (
    Button, DataTable, Footer, Header,
    Label, Static, TabbedContent, TabPane
)
from textual.containers import Container, Horizontal, Vertical

# Severity order for sorting
_SEV_ORDER = {"critical": 0, "high": 1, "medium": 2, "low": 3, "informational": 4}

_SEV_STYLES = {
    "critical":     ("bold red",     "🔴"),
    "high":         ("yellow",       "🟠"),
    "medium":       ("dark_orange",  "🟡"),
    "low":          ("green",        "🟢"),
    "informational": ("dim",         "⚪"),
}


def _sev_markup(sev: str) -> str:
    style, icon = _SEV_STYLES.get(sev.lower(), ("white", "●"))
    return f"[{style}]{icon} {sev.upper()}[/{style}]"


class FindingsBrowserScreen(Screen):
    """
    Filterable, sortable findings browser.

    Usage::

        app.push_screen(FindingsBrowserScreen(findings=result.findings_all))
    """

    BINDINGS = [
        ("escape", "app.pop_screen", "Back"),
        ("e",      "export_pdf",     "Export PDF"),
        ("1",      "filter_critical", "CRITICAL only"),
        ("2",      "filter_high",    "HIGH only"),
        ("a",      "filter_all",     "All severities"),
    ]

    def __init__(self, findings: list):
        super().__init__()
        self._all_findings = findings
        self._active_filter = "all"

    def compose(self) -> ComposeResult:
        yield Header()

        with Container(id="scan-container"):
            # Toolbar
            with Horizontal(id="scan-header"):
                yield Static(
                    f"📋  [bold]{len(self._all_findings)}[/bold] Findings",
                    id="scan-title",
                )
                yield Static("1=Critical  2=High  A=All  E=Export", id="scan-status")

            # Filter buttons
            with Horizontal(id="button-row"):
                yield Button("All",      id="f-all",      classes="action-card")
                yield Button("Critical", id="f-critical", classes="action-card -primary")
                yield Button("High",     id="f-high",     classes="action-card")
                yield Button("Medium",   id="f-medium",   classes="action-card")
                yield Button("Low",      id="f-low",      classes="action-card")

            # Findings table
            table = DataTable(id="findings-panel", show_cursor=True, zebra_stripes=True)
            table.add_columns("Sev", "File", "Line", "Finding", "Confidence")
            yield table

            # Detail panel
            yield Static("", id="log-panel")

            # Footer actions
            with Horizontal(id="result-footer"):
                yield Button("📄 Export PDF", id="btn-export")
                yield Button("← Back",       id="btn-new-scan")

        yield Footer()

    def on_mount(self) -> None:
        self._populate_table(self._all_findings)

    # ── Table population ──────────────────────────────────────────────────────

    def _populate_table(self, findings: list) -> None:
        table = self.query_one("#findings-panel", DataTable)
        table.clear()

        sorted_findings = sorted(
            findings,
            key=lambda f: _SEV_ORDER.get(str(getattr(f, "severity", "low")).lower(), 5),
        )

        for f in sorted_findings:
            sev = str(getattr(f, "severity", "?")).lower()
            table.add_row(
                _sev_markup(sev),
                str(getattr(f, "file_path", getattr(f, "file", "?"))),
                str(getattr(f, "line", "?")),
                str(getattr(f, "title", getattr(f, "message", "?"))),
                f"{getattr(f, 'confidence', 0.0):.0%}",
                key=str(id(f)),
            )

    # ── Row selection — show detail ───────────────────────────────────────────

    def on_data_table_row_selected(self, event: DataTable.RowSelected) -> None:
        """Show the full description and suggestion when a row is selected."""
        idx = event.data_table.get_row_index(event.row_key)
        if idx is None or idx >= len(self._all_findings):
            return

        filtered = self._get_filtered()
        try:
            f = filtered[idx]
        except IndexError:
            return

        desc = getattr(f, "description", "")
        suggest = getattr(f, "suggestion", "")

        detail = ""
        if desc:
            detail += f"[bold]Description:[/bold] {desc}\n"
        if suggest:
            detail += f"[bold cyan]Suggestion:[/bold cyan]  {suggest}"

        self.query_one("#log-panel", Static).update(detail or "(no details)")

    # ── Filter actions ────────────────────────────────────────────────────────

    def _get_filtered(self) -> list:
        f = self._active_filter
        if f == "all":
            return self._all_findings
        return [
            x for x in self._all_findings
            if str(getattr(x, "severity", "")).lower() == f
        ]

    def _apply_filter(self, sev: str) -> None:
        self._active_filter = sev
        self._populate_table(self._get_filtered())

    def action_filter_critical(self) -> None:
        self._apply_filter("critical")

    def action_filter_high(self) -> None:
        self._apply_filter("high")

    def action_filter_all(self) -> None:
        self._apply_filter("all")

    def action_export_pdf(self) -> None:
        self._do_export()

    # ── Button events ─────────────────────────────────────────────────────────

    def on_button_pressed(self, event: Button.Pressed) -> None:
        btn_id = event.button.id or ""
        filter_map = {
            "f-all": "all", "f-critical": "critical",
            "f-high": "high", "f-medium": "medium", "f-low": "low",
        }
        if btn_id in filter_map:
            self._apply_filter(filter_map[btn_id])
        elif btn_id == "btn-export":
            self._do_export()
        elif btn_id == "btn-new-scan":
            self.app.pop_screen()

    def _do_export(self) -> None:
        try:
            from pathlib import Path
            from codevigil.reporting.pdf import generate_pdf
            out = generate_pdf(self._all_findings, output_dir=Path("."))
            self.notify(f"✅ PDF saved: {out}", severity="information")
        except Exception as e:
            self.notify(f"PDF export failed: {e}", severity="error")
