"""
tui/screens/scan.py — Live scan progress screen with findings table.

Runs the full CodeVigil pipeline in a background thread so the TUI
stays responsive. Streams log lines via worker → RichLog widget.
"""

from __future__ import annotations

import threading
from pathlib import Path
from typing import Optional

from textual.app import ComposeResult
from textual.screen import Screen
from textual.widgets import (
    Button, DataTable, Footer, Header,
    Label, ProgressBar, RichLog, Static
)
from textual.containers import Container, Horizontal, Vertical
from textual.worker import Worker

from codevigil.tui.config import TUIConfig

# Severity → colour mapping for the findings table
_SEV_STYLE = {
    "CRITICAL": "bold red",
    "HIGH":     "yellow",
    "MEDIUM":   "dark_orange",
    "LOW":      "green",
}


class ScanScreen(Screen):
    """Full-screen scan progress and results viewer."""

    BINDINGS = [("escape", "app.pop_screen", "Back")]

    def __init__(self, scan_path: str, provider: str):
        super().__init__()
        self.scan_path = scan_path
        self.provider = provider
        self.cfg = TUIConfig()
        self._findings: list = []

    def compose(self) -> ComposeResult:
        yield Header()

        with Container(id="scan-container"):
            with Horizontal(id="scan-header"):
                yield Static(
                    f"🔍  Scanning  [bold cyan]{self.scan_path}[/bold cyan]",
                    id="scan-title",
                )
                yield Static("", id="scan-status")

            yield ProgressBar(id="progress-bar", show_eta=False, show_percentage=False)

            yield RichLog(id="log-panel", highlight=True, markup=True)

            # Findings table (hidden until scan completes)
            table = DataTable(id="findings-panel", show_cursor=True)
            table.add_columns("Sev", "File", "Line", "Finding")
            table.display = False
            yield table

            with Horizontal(id="result-footer"):
                yield Button("📄 Export PDF", id="btn-export")
                yield Button("🔄 New Scan",   id="btn-new-scan", variant="success")

        yield Footer()

    # ── Lifecycle ─────────────────────────────────────────────────────────────

    def on_mount(self) -> None:
        """Start the scan in a background thread when the screen mounts."""
        self.query_one("#btn-export", Button).display = False
        self._start_scan()

    # ── Background scan ───────────────────────────────────────────────────────

    def _start_scan(self) -> None:
        """Kick off the scan in a daemon thread."""
        thread = threading.Thread(target=self._run_scan, daemon=True)
        thread.start()

    def _run_scan(self) -> None:
        """Runs in a background thread — posts messages back to the TUI."""
        self.call_from_thread(self._log, f"Provider: [bold]{self.provider}[/bold]")
        self.call_from_thread(self._log, f"Target:   [bold]{self.scan_path}[/bold]\n")

        try:
            from codevigil.providers.factory import ProviderFactory
            from codevigil.core.orchestrator import CodeVigilOrchestrator
            from codevigil.core.session import SessionManager

            # Ensure API key is set
            api_key = self.cfg.get_api_key(self.provider)
            if not api_key:
                self.call_from_thread(
                    self._log,
                    "[bold red]❌ No API key found for this provider.[/bold red]\n"
                    "Press [bold]P[/bold] to open Provider Setup.",
                )
                self.call_from_thread(self._set_status, "❌ No API key")
                return

            self.call_from_thread(self._log, "✅ API key loaded\n")
            self.call_from_thread(self._set_progress, 10)

            # Build provider
            self.call_from_thread(self._log, f"Loading provider [bold]{self.provider}[/bold]...")
            try:
                provider = ProviderFactory.create(self.provider)
            except Exception as e:
                self.call_from_thread(self._log, f"[red]Provider error: {e}[/red]")
                self.call_from_thread(self._set_status, "❌ Provider error")
                return

            self.call_from_thread(self._log, "✅ Provider ready\n")
            self.call_from_thread(self._set_progress, 20)

            # Create session
            session = SessionManager()
            self.call_from_thread(self._set_progress, 30)

            # Run orchestrator
            self.call_from_thread(self._log, "🚀 Starting full scan pipeline...\n")
            orch = CodeVigilOrchestrator(
                provider=provider,
                session=session,
                root_path=Path(self.scan_path),
            )

            self.call_from_thread(self._set_status, "⏳ Scanning…")
            result = orch.run_scan(Path(self.scan_path))

            self.call_from_thread(self._set_progress, 90)
            self.call_from_thread(self._log, "\n✅ Scan complete!")
            self.call_from_thread(self._handle_result, result)

        except Exception as exc:
            self.call_from_thread(
                self._log,
                f"\n[bold red]❌ Scan failed:[/bold red] {exc}",
            )
            self.call_from_thread(self._set_status, "❌ Failed")

    # ── TUI helpers (called from main thread via call_from_thread) ────────────

    def _log(self, text: str) -> None:
        self.query_one("#log-panel", RichLog).write(text)

    def _set_status(self, text: str) -> None:
        self.query_one("#scan-status", Static).update(text)

    def _set_progress(self, value: int) -> None:
        bar = self.query_one("#progress-bar", ProgressBar)
        bar.update(total=100, progress=value)

    def _handle_result(self, result) -> None:
        """Populate the findings table once scan finishes."""
        self._set_progress(100)

        findings = getattr(result, "findings_all", [])
        self._findings = findings

        count = len(findings)
        self._set_status(f"✅  {count} finding(s)")

        table = self.query_one("#findings-panel", DataTable)

        if findings:
            table.display = True
            for f in findings[:200]:
                sev = getattr(f, "severity", "?")
                sev_style = _SEV_STYLE.get(str(sev).upper(), "white")
                table.add_row(
                    f"[{sev_style}]{sev}[/{sev_style}]",
                    getattr(f, "file_path", "?"),
                    str(getattr(f, "line", "?")),
                    getattr(f, "title", getattr(f, "description", "?")),
                )
            self._log(f"\n📋  {count} finding(s) shown in table below.")
        else:
            self._log("\n[green]✅ No findings — clean codebase![/green]")

        self.query_one("#btn-export", Button).display = True

    # ── Button events ─────────────────────────────────────────────────────────

    def on_button_pressed(self, event: Button.Pressed) -> None:
        btn_id = event.button.id or ""

        if btn_id == "btn-new-scan":
            self.app.pop_screen()

        elif btn_id == "btn-export":
            self._export_pdf()

    def _export_pdf(self) -> None:
        """Trigger PDF export from the session."""
        self._log("\n📄 Exporting PDF report...")
        try:
            from codevigil.reporting.pdf import generate_pdf
            out = generate_pdf(self._findings, output_dir=Path("."))
            self._log(f"[green]✅ PDF saved: {out}[/green]")
        except Exception as e:
            self._log(f"[red]PDF export failed: {e}[/red]")
