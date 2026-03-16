"""
tui/overlays.py — Picker overlay widgets (Stitch design update).

ModelPickerOverlay  — SELECT MODEL list with checkmarks + API key input
TaskPickerOverlay   — Full Scan / PR Review / Quick Scan picker
"""

from __future__ import annotations

from textual.app import ComposeResult
from textual.message import Message
from textual.screen import ModalScreen
from textual.widgets import Button, Input, Label, Static
from textual.containers import Container, Vertical, Horizontal

from codevigil.tui.config import TUIConfig, PROVIDER_GROUPS


# ── Model list ────────────────────────────────────────────────────────────────

_MODELS: list[dict] = [
    {"id": "gemini-2.5-pro",    "label": "Gemini 2.5 Pro",      "badge": "New", "desc": "Google — best reasoning, highest quality"},
    {"id": "gemini-2.0-flash",  "label": "Gemini 2.0 Flash",     "badge": "",    "desc": "Google — fast and free tier available"},
    {"id": "claude-sonnet-4-6", "label": "Claude Sonnet 4.6",    "badge": "",    "desc": "Anthropic — excellent code understanding"},
    {"id": "claude-opus-4-6",   "label": "Claude Opus 4.6",      "badge": "",    "desc": "Anthropic — maximum depth, slower"},
    {"id": "gpt-4.1",           "label": "GPT-4.1",              "badge": "",    "desc": "OpenAI — strong general-purpose model"},
    {"id": "gpt-5-mini",        "label": "GPT-5 Mini",           "badge": "New", "desc": "OpenAI — fast, great for iterative review"},
    {"id": "deepseek",          "label": "DeepSeek V3",          "badge": "",    "desc": "Open source — strong code model"},
    {"id": "codestral",         "label": "Codestral (Mistral)",  "badge": "",    "desc": "Mistral — code-specialized model"},
]


# ── Model Picker ──────────────────────────────────────────────────────────────

class ModelPickerOverlay(ModalScreen[object]):
    """
    Stitch-style model picker.

    Shows a SELECT MODEL header, scrollable list with checkmarks,
    and an API key input field at the bottom.
    """

    class Result:
        def __init__(self, provider: str):
            self.provider = provider

    DEFAULT_CSS = """
    ModelPickerOverlay {
        align: center middle;
    }
    """

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.cfg       = TUIConfig()
        self._selected = self.cfg.selected_provider

    def compose(self) -> ComposeResult:
        yield Static("SELECT MODEL", classes="picker-title")
        for m in _MODELS:
            is_selected  = m["id"] == self._selected
            selected_cls = "-selected" if is_selected else ""
            check        = "✓  " if is_selected else "   "
            badge_markup = f' [on #57a5ff] {m["badge"]} [/on #57a5ff]' if m["badge"] else ""
            yield Button(
                f'{check}{m["label"]}{badge_markup}\n[dim]{m["desc"]}[/dim]',
                id=f"model-{m['id'].replace('.', '_').replace('-', '_')}",
                classes=f"picker-item {selected_cls}",
            )

        # API key section at the bottom
        yield Static("─" * 40)
        yield Static("🔑  API KEY", classes="picker-api-label")
        with Horizontal(id="api-key-row"):
            yield Input(
                password=True,
                placeholder="sk-••••••••••••••••••••••••••",
                id="picker-api-input",
                classes="picker-api-input",
            )
            yield Button("Save", id="btn-save-key")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        btn_id = event.button.id or ""
        if btn_id.startswith("model-"):
            raw = btn_id[6:]
            for m in _MODELS:
                sanitised = m["id"].replace(".", "_").replace("-", "_")
                if sanitised == raw:
                    self._selected             = m["id"]
                    self.cfg.selected_provider = m["id"]
                    self.dismiss(self.Result(m["id"]))
                    break

        elif btn_id == "btn-save-key":
            inp = self.query_one("#picker-api-input", Input)
            key = inp.value.strip()
            if key and self._selected:
                self.cfg.set_api_key(self._selected, key)
                self.app.notify(f"✅ API key saved for {self._selected}", timeout=4)
                inp.value = ""

    def on_input_submitted(self, event: Input.Submitted) -> None:
        """Save API key when user hits Enter in the API key field."""
        if event.input.id == "picker-api-input":
            key = event.value.strip()
            if key and self._selected:
                self.cfg.set_api_key(self._selected, key)
                self.app.notify(f"✅ API key saved for {self._selected}", timeout=4)
            event.input.value = ""


# ── Task Picker ───────────────────────────────────────────────────────────────

_TASK_MODES = [
    {
        "id":    "full_scan",
        "label": "Full Codebase Scan",
        "desc":  "Deep 6-phase AI review of an entire repo or directory. "
                 "Best for audits, new projects, or release gates.",
        "icon":  "🔍",
    },
    {
        "id":    "pr_review",
        "label": "PR Review",
        "desc":  "Review only the changed files in a pull request. "
                 "Posts inline comments + quality gate check run.",
        "icon":  "🔀",
    },
    {
        "id":    "quick_scan",
        "label": "Quick Scan",
        "desc":  "Fast, rules-only pass (no AI). Instant results, "
                 "great for CI pre-checks.",
        "icon":  "▸",
    },
]


class TaskPickerOverlay(ModalScreen[object]):
    """Task mode picker: Full Scan / PR Review / Quick Scan."""

    class Result:
        def __init__(self, mode: str):
            self.mode = mode

    DEFAULT_CSS = """
    TaskPickerOverlay {
        align: center middle;
    }
    """

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._selected = "full_scan"

    def compose(self) -> ComposeResult:
        yield Static("SCAN MODE", classes="picker-title")
        for t in _TASK_MODES:
            is_selected  = t["id"] == self._selected
            selected_cls = "-selected" if is_selected else ""
            check        = "✓  " if is_selected else "   "
            yield Button(
                f'{check}{t["icon"]}  {t["label"]}\n[dim]{t["desc"]}[/dim]',
                id=f"task-{t['id']}",
                classes=f"picker-item {selected_cls}",
            )

    def on_button_pressed(self, event: Button.Pressed) -> None:
        btn_id = event.button.id or ""
        if btn_id.startswith("task-"):
            task_id = btn_id[5:]
            for t in _TASK_MODES:
                if t["id"] == task_id:
                    self._selected = task_id
                    self.dismiss(self.Result(task_id))
                    break

class ReviewConfigOverlay(ModalScreen[object]):
    """Config picker for PR Review mode."""

    class Result:
        def __init__(self, config):
            self.config = config

    DEFAULT_CSS = """
    ReviewConfigOverlay {
        align: center middle;
    }
    ReviewConfigOverlay > Container {
        width: 60%;
        height: auto;
        background: #161b22;
        border: solid #30363d;
        padding: 1 2;
    }
    """

    def compose(self) -> ComposeResult:
        from textual.widgets import RadioSet, RadioButton, Checkbox, Input, Label, Button
        from textual.containers import Vertical, Horizontal, Container
        with Container():
            yield Label("REVIEW CONFIGURATION", classes="picker-title")
            
            yield Label("Style")
            with RadioSet(id="style"):
                yield RadioButton("Strict", id="style-strict")
                yield RadioButton("Balanced", id="style-balanced", value=True)
                yield RadioButton("Lenient", id="style-lenient")
            
            yield Label("Focus Areas")
            with Horizontal():
                with Vertical():
                    yield Checkbox("Security", id="focus-security")
                    yield Checkbox("Bugs", id="focus-bugs")
                with Vertical():
                    yield Checkbox("Performance", id="focus-performance")
                    yield Checkbox("Testing", id="focus-testing")
                with Vertical():
                    yield Checkbox("Style", id="focus-style")
                    yield Checkbox("Documentation", id="focus-documentation")

            yield Label("Custom Instructions")
            yield Input(placeholder="e.g. We use snake_case", id="instructions")
            
            yield Label("Max Review Minutes (timeout)")
            yield Input(value="10", id="max-time")
            
            with Horizontal(classes="btn-row"):
                yield Button("Apply", id="apply", variant="success")
                yield Button("Cancel", id="cancel", variant="error")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        from codevigil.core.schemas import ReviewConfig
        try:
            btn_id = event.button.id or ""
        except:
            btn_id = ""
        if btn_id == "cancel":
            self.dismiss(None)
        elif btn_id == "apply":
            style = "balanced"
            if self.query_one("#style-strict").value: style = "strict"
            elif self.query_one("#style-lenient").value: style = "lenient"
            
            focus = []
            if self.query_one("#focus-security").value: focus.append("security")
            if self.query_one("#focus-bugs").value: focus.append("bugs")
            if self.query_one("#focus-performance").value: focus.append("performance")
            if self.query_one("#focus-style").value: focus.append("style")
            if self.query_one("#focus-testing").value: focus.append("testing")
            if self.query_one("#focus-documentation").value: focus.append("documentation")
            
            try:
                max_time = int(self.query_one("#max-time").value)
            except:
                max_time = 10
                
            instructions = self.query_one("#instructions").value.strip()
            
            config = ReviewConfig(
                style=style,
                focus_areas=focus,
                custom_instructions=instructions,
                max_review_minutes=max_time
            )
            self.dismiss(self.Result(config))

class CostDashboardOverlay(ModalScreen):
    """
    AUDIT D3: Display spend analytics.
    """
    DEFAULT_CSS = """
    CostDashboardOverlay {
        align: center middle;
    }
    CostDashboardOverlay > Container {
        width: 70%;
        height: auto;
        background: #161b22;
        border: thick #30363d;
        padding: 2;
    }
    .cost-grid {
        layout: horizontal;
        height: 5;
    }
    .cost-box {
        width: 25%;
        border: solid #30363d;
        padding: 1;
        content-align: center middle;
    }
    """

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        from codevigil.core.cost_monitor import CostMonitor
        self.monitor = CostMonitor()
        self.report = self.monitor.get_daily_report(days=30)

    def compose(self) -> ComposeResult:
        with Container():
            yield Label("CODEVIGIL COST ANALYTICS", classes="picker-title")
            
            with Horizontal(classes="cost-grid"):
                yield Vertical(Label("[bold]Total Spend[/]"), Label(f"[red]${self.report['total_cost_usd']:.2f}[/]"), classes="cost-box")
                yield Vertical(Label("[bold]Total Scans[/]"), Label(f"[green]{self.report['total_scans']}[/]"), classes="cost-box")
                yield Vertical(Label("[bold]Cache Hits[/]"), Label(f"[cyan]{self.report['cache_hit_rate']*100:.1f}%[/]"), classes="cost-box")
                yield Vertical(Label("[bold]Avg/Scan[/]"), Label(f"[yellow]${self.report['avg_cost_per_scan']:.2f}[/]"), classes="cost-box")

            yield Static("\n[bold]Spend by Model[/]")
            for model, data in self.report["by_model"].items():
                yield Static(f"• {model}: [red]${data['cost']:.4f}[/] ({data['calls']} calls)")

            if self.report["recommendations"]:
                yield Static("\n[bold yellow]💡 Recommendations[/]")
                for rec in self.report["recommendations"]:
                    yield Static(f"  {rec}")

            yield Horizontal(
                Button("Close", id="close", variant="primary"),
                classes="btn-row"
            )

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "close":
            self.dismiss()
