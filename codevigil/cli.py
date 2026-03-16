import asyncio
import json
import warnings
from pathlib import Path
from typing import Optional

# Suppress harmless LangChain/Pydantic serializer warnings that spam the console
warnings.filterwarnings("ignore", message="Pydantic serializer warnings")

import typer
from rich.console import Console
from rich.table import Table
from rich import box
from rich.panel import Panel
import click

from codevigil.core.orchestrator import CodeVigilOrchestrator
from codevigil.providers.factory import ProviderFactory

app = typer.Typer(
    help="CodeVigil: Senior-Level AI Code Reviewer",
    invoke_without_command=True,  # Allow calling with no subcommand (launches TUI)
)
console = Console()


@app.callback(invoke_without_command=True)
def main(
  ctx: typer.Context,
  tui: bool = typer.Option(
    False, "--tui",
    help="Launch the interactive Terminal UI"
  ),
  version: bool = typer.Option(
    False, "--version", "-v",
    help="Show version and exit"
  )
):
    if version:
        from codevigil import __version__
        console.print(f"CodeVigil v{__version__}")
        raise typer.Exit()
    
    if tui:
        launch_tui()
        return
    
    if ctx.invoked_subcommand is None:
        console.print("""
[bold blue]CodeVigil[/bold blue] — AI-powered code reviewer

[bold]Usage:[/bold]
  codevigil scan .              Full scan
  codevigil scan . --diff       Scan changed files only
  codevigil triage .            Dry-run risk analysis
  codevigil verify brd.md       BRD traceability check
  codevigil costs               Token spend dashboard
  codevigil tui                 Launch Terminal UI
  codevigil --help              Full command reference

[bold]Quick start:[/bold]
  codevigil scan . --style lenient
  codevigil scan . --diff --brd requirements.md

[dim]Tip: use --tui flag or 'codevigil tui' for 
interactive mode[/dim]
""")

@app.command()
def tui():
    """Launch the Terminal UI explicitly."""
    launch_tui()

def launch_tui():
    from codevigil.tui.app import launch
    launch()

def launch_tui_direct():
    """Entry point for cvtui shortcut command."""
    launch_tui()


# scan
# ──────────────────────────────────────────────────────────────────────────────

@app.command()
def scan(
    target_path: str = typer.Argument(..., help="Local directory path or GitHub URL to scan"),
    brd: Optional[str] = typer.Option(
        None, "--brd", "-b",
        help="Path to a Markdown BRD file for Phase 4 verification"
    ),
    provider: str = typer.Option(
        "gemini", "--provider", "-p",
        help="LLM provider alias to use. Run `codevigil providers` to see all options."
    ),
    diff: bool = typer.Option(
        False, "--diff", "-d",
        help="Enable diff-only mode: analyse only changed + impacted files"
    ),
    base: str = typer.Option(
        "main", "--base",
        help="Git ref to diff against (branch, tag, or commit). Only used with --diff."
    ),
    head: str = typer.Option(
        "HEAD", "--head",
        help="Git ref for current state. Only used with --diff."
    ),
    agents: Optional[str] = typer.Option(
        None, "--agents",
        help="Comma-separated agent list (e.g. architect,developer)"
    ),
    fmt: Optional[str] = typer.Option(
        None, "--format",
        help="Output format (pdf, html, etc)"
    ),
    max_cost: float = typer.Option(
        1.00, "--max-cost",
        help="Max spend per scan in USD"
    ),
    style:        str  = typer.Option("balanced", help="strict|balanced|lenient"),
    focus:        list[str] = typer.Option([], help="Focus areas (repeatable)"),
    instructions: str  = typer.Option("", help="Custom review instructions"),
    max_time:     int  = typer.Option(10, help="Max review time in minutes"),
    github_pr:    int  = typer.Option(None, help="Post results to GitHub PR number"),
    github_repo:  str  = typer.Option(None, help="GitHub repo 'owner/repo'"),
    depth:        int  = typer.Option(2, "--depth", help="Scan depth: 0(triage only), 1(Wave 1), 2(Full)"),
):

    """
    Run the full 6-Phase CodeVigil pipeline on a target repository.

    Examples:\n
      codevigil scan ./my-project\n
      codevigil scan https://github.com/org/repo --provider gemini\n
      codevigil scan ./my-project --diff --base develop\n
      codevigil scan ./my-project --diff --base HEAD~3
    """
    import os
    from codevigil.core.schemas import ReviewConfig
    
    review_config = ReviewConfig(
        style=style,
        focus_areas=focus,
        custom_instructions=instructions,
        max_review_minutes=max_time,
        scan_depth=depth
    )

    
    # set env vars if github flags provided
    if github_pr is not None:
        os.environ["GITHUB_PR_NUMBER"] = str(github_pr)
    if github_repo:
        os.environ["GITHUB_REPOSITORY"] = github_repo

    try:
        orchestrator = CodeVigilOrchestrator(
            target_path=target_path,
            brd_path=brd,
            provider_name=provider,
            diff_base=base if diff else None,
            diff_head=head if diff else None,
            max_cost=max_cost,
        )
        asyncio.run(orchestrator.run_scan(review_config=review_config))

    except FileNotFoundError as e:
        console.print(f"\n❌ [bold red]File Error:[/bold red] {e}")
        raise typer.Exit(1)
    except ValueError as e:
        console.print(f"\n❌ [bold red]Configuration Error:[/bold red] {e}")
        console.print("   Run [cyan]codevigil providers[/cyan] to see available providers.")
        raise typer.Exit(1)
    except Exception as e:
        console.print(f"\n💥 [bold red]Critical Pipeline Failure:[/bold red] {e}")
        raise typer.Exit(1)


# verify
# ──────────────────────────────────────────────────────────────────────────────

@app.command()
def verify(
    brd: str = typer.Argument(..., help="Path to the .md BRD file"),
    provider: str = typer.Option(
        "gemini", "--provider", "-p",
        help="LLM provider to use for parsing and verification"
    ),
    session_db: Optional[str] = typer.Option(
        None, "--session", "-s",
        help="Path to an existing session SQLite database to verify against. "
             "If omitted, starts a fresh in-memory session."
    ),
):
    """
    Standalone Phase 4: parse a BRD and verify it against an existing scan session.

    Useful for re-running BRD verification after editing requirements without
    paying for a full re-scan of the codebase.

    Examples:\n
      codevigil verify requirements.md\n
      codevigil verify requirements.md --session ./previous_scan.db --provider gemini-2.5-pro
    """
    from codevigil.core.session import SessionManager
    from codevigil.agents.product_manager_agent import ProductManagerAgent

    brd_path = Path(brd).resolve()
    if not brd_path.exists():
        console.print(f"❌ [bold red]BRD file not found:[/bold red] {brd_path}")
        raise typer.Exit(1)

    try:
        provider_instance = ProviderFactory.create(provider)
    except ValueError as e:
        console.print(f"❌ [bold red]Provider Error:[/bold red] {e}")
        raise typer.Exit(1)

    db_path = session_db if session_db else ":memory:"
    session = SessionManager(db_path=db_path)

    console.print("\n⚖️  [bold blue]Standalone BRD Verification[/bold blue]")
    console.print(f"   ↳ Provider:  [cyan]{type(provider_instance).__name__}[/cyan]")
    console.print(f"   ↳ BRD file:  [dim]{brd_path}[/dim]")
    console.print(f"   ↳ Session:   [dim]{db_path}[/dim]")

    # ProductManagerAgent handles BRD parsing + verification holistically
    try:
        pm_agent = ProductManagerAgent(session, provider_instance, brd_path.parent)
        pm_agent.verify_brd(brd_path)
    except Exception as e:
        console.print(f"\n💥 [bold red]Verification Failure:[/bold red] {e}")
        raise typer.Exit(1)


# ──────────────────────────────────────────────────────────────────────────────
# providers  — reads directly from the registry, zero hardcoding
# ──────────────────────────────────────────────────────────────────────────────

@app.command()
def providers():
    """
    List all registered LLM providers and their CLI aliases.

    Reads directly from the provider registry — adding a new provider file
    automatically makes it appear here with no changes needed in cli.py.

    Example:\n
      codevigil providers
    """
    registry = ProviderFactory.list_providers()

    # Deduplicate: registry maps alias → class, collapse to class → [aliases]
    seen: dict = {}
    for alias, cls in sorted(registry.items()):
        seen.setdefault(cls, []).append(alias)

    console.print()
    console.print(Panel.fit(
        "[bold cyan]CodeVigil — Registered LLM Providers[/bold cyan]",
        border_style="cyan"
    ))
    console.print()

    table = Table(
        box=box.ROUNDED,
        show_header=True,
        header_style="bold white",
        border_style="dim",
        expand=False,
    )
    table.add_column("Provider",          style="bold cyan",  no_wrap=True)
    table.add_column("CLI Aliases",       style="green",      no_wrap=False, max_width=48)
    table.add_column("Env Variable",      style="yellow",     no_wrap=True)
    table.add_column("Structured Output", style="white",      no_wrap=True)
    table.add_column("Notes",             style="dim",        no_wrap=False)

    for cls, aliases in seen.items():
        # Generic shorthand aliases first (those whose value != the alias itself)
        generic = sorted(a for a in aliases if cls.MODEL_ALIASES.get(a) != a)
        model   = sorted(a for a in aliases if a not in generic)
        ordered = generic + model

        structured_label = (
            "✅ Native (tool calling)" if cls.STRUCTURED_OUTPUT == "native"
            else "⚠️  Repair loop"
        )

        alias_display = "  ".join(
            f"[bold]{a}[/bold]" if i == 0 else a
            for i, a in enumerate(ordered)
        )

        table.add_row(
            cls.__name__.replace("Provider", ""),
            alias_display,
            cls.ENV_VAR,
            structured_label,
            cls.NOTE,
        )

    console.print(table)
    console.print()
    console.print(
        "Usage:   [bold green]codevigil scan <target> --provider [/bold green]"
        "[bold cyan]<alias>[/bold cyan]"
    )
    console.print(
        "Example: codevigil scan ./my-repo --provider [cyan]gemini-2.5-pro[/cyan]"
    )
    console.print()


# triage
# ──────────────────────────────────────────────────────────────────────────────

@app.command()
def triage(
    target_path: str = typer.Argument(..., help="Local directory path or GitHub URL"),
    top: int = typer.Option(
        20, "--top", "-n",
        help="Number of highest-priority files to display"
    ),
    json_output: bool = typer.Option(
        False, "--json",
        help="Output raw JSON instead of a table (useful for scripting)"
    ),
):
    """
    Dry-run Phase 1 & 2 only — show which files would be scanned and their
    dependency impact scores, without spending any LLM tokens.

    Files are ranked by dependant_count (blast radius). High-count files are
    scanned first and get severity elevation during a real scan.

    Examples:\n
      codevigil triage ./my-project\n
      codevigil triage https://github.com/org/repo --top 10\n
      codevigil triage ./my-project --json | jq '.[:5]'
    """
    from codevigil.core.session import SessionManager
    from codevigil.core.sandbox import sandbox_session
    from codevigil.ingestion.loader import ProjectLoader
    from codevigil.ingestion.detector import ProjectDetector
    from codevigil.core.mapper import CodeMapper

    console.print("\n🔍 [bold blue]CodeVigil Triage (dry-run — no LLM calls)[/bold blue]")
    console.print(f"   ↳ Target: [dim]{target_path}[/dim]\n")

    try:
        with sandbox_session() as (sandbox_dir, _):
            loader       = ProjectLoader(sandbox_dir)
            project_root = loader.load(target_path)

            detector   = ProjectDetector(project_root)
            tech_stack = detector.detect()
            console.print(
                f"   ↳ Detected Stack: [green]{tech_stack['language'].upper()}[/green]"
                f" / [green]{tech_stack['framework'].upper()}[/green]"
            )

            session = SessionManager()
            mapper  = CodeMapper(session, project_root)

            summary_files  = list(loader.get_summary_manifest())
            analysis_files = list(loader.get_file_manifest())

            for f in summary_files:
                mapper.build_graph(f)
            mapper.update_dependant_counts()

            with session.get_connection() as conn:
                rows = conn.execute("""
                    SELECT ms.file_path, ms.dependant_count,
                           COUNT(dg.source_file) as imports_count
                    FROM module_summaries ms
                    LEFT JOIN dep_graph dg ON dg.source_file = ms.file_path
                    GROUP BY ms.file_path
                    ORDER BY ms.dependant_count DESC, imports_count DESC
                    LIMIT ?
                """, (top,)).fetchall()

            analysis_set = {str(f.relative_to(project_root)) for f in analysis_files}

            if json_output:
                output = [
                    {
                        "file":            row["file_path"],
                        "dependant_count": row["dependant_count"],
                        "imports_count":   row["imports_count"],
                        "in_analysis":     row["file_path"] in analysis_set,
                    }
                    for row in rows
                ]
                console.print(json.dumps(output, indent=2))
                return

            table = Table(
                title=f"Top {top} files by blast radius (dependant_count)",
                box=box.ROUNDED,
                show_header=True,
                header_style="bold white",
                border_style="dim",
                expand=False,
            )
            table.add_column("#",              style="dim",         width=4)
            table.add_column("File",           style="cyan",        no_wrap=False)
            table.add_column("Dependants ↑",   style="bold yellow", justify="right", width=12)
            table.add_column("Imports",        style="dim",         justify="right", width=9)
            table.add_column("Elevation Risk", style="bold",        width=16)
            table.add_column("Analysis Chain", style="dim",         width=15)

            for i, row in enumerate(rows, 1):
                count = row["dependant_count"]
                risk = _risk_label(count)
                in_analysis = row["file_path"] in analysis_set
                chain_label = "[green]✅ included[/green]" if in_analysis else "[dim]summary only[/dim]"

                table.add_row(str(i), row["file_path"], str(count),
                              str(row["imports_count"]), risk, chain_label)

            console.print(table)
            console.print()

            total_analysis = len(analysis_files)
            total_summary  = len(summary_files)
            total_tasks    = total_analysis * 3 + total_summary

            console.print("   📊 [bold]Scan estimate:[/bold]")
            console.print(f"      Analysis files (quality/security/perf): [cyan]{total_analysis}[/cyan]")
            console.print(f"      Summary files (all incl. tests/alembic): [cyan]{total_summary}[/cyan]")
            console.print(f"      Total LLM tasks if scanned:              [yellow]{total_tasks}[/yellow]")
            console.print()
            console.print(
                "   ℹ️  Files with [yellow]dependant_count ≥ 5[/yellow] will have HIGH findings "
                "elevated to [red]CRITICAL[/red] during a real scan."
            )
            console.print()
    except Exception as e:
        console.print(f"\n💥 [bold red]Triage Failure:[/bold red] {e}")
        raise typer.Exit(1)

# report

@app.command()
def report(
    session_db: str = typer.Argument(..., help="Path to an existing session SQLite database"),
    output: str = typer.Option(
        "codevigil_report.pdf", "--output", "-o",
        help="Output path for the regenerated PDF report"
    ),
):
    """
    Regenerate a PDF report from an existing scan session database — no LLM calls.

    Example:\n
      codevigil report ./my_scan_session.db --output final_report.pdf
    """
    from codevigil.core.session import SessionManager
    from collections import defaultdict
    import markdown

    db_path = Path(session_db).resolve()
    if not db_path.exists():
        console.print(f"❌ [bold red]Session database not found:[/bold red] {db_path}")
        raise typer.Exit(1)

    console.print("\n📄 [bold blue]Regenerating Markdown Report[/bold blue]")
    console.print(f"   ↳ Session: [dim]{db_path}[/dim]")

    session = SessionManager(db_path=str(db_path))

    with session.get_connection() as conn:
        findings = conn.execute("""
            SELECT * FROM findings
            ORDER BY file_path ASC,
                CASE severity
                    WHEN 'CRITICAL' THEN 1 WHEN 'HIGH'   THEN 2
                    WHEN 'MEDIUM'   THEN 3 WHEN 'LOW'    THEN 4
                    ELSE 5
                END
        """).fetchall()

        critical    = conn.execute("SELECT COUNT(*) FROM findings WHERE severity='CRITICAL'").fetchone()[0]
        high        = conn.execute("SELECT COUNT(*) FROM findings WHERE severity='HIGH'").fetchone()[0]
        brd_results = conn.execute("SELECT * FROM brd_requirements").fetchall()

    if not findings and not brd_results:
        console.print("   ↳ [yellow]No findings or BRD results in this session.[/yellow]")
        raise typer.Exit(0)

    try:
        grouped = defaultdict(list)
        for row in findings:
            grouped[str(row["file_path"])].append(row)

        md = _build_report_markdown(grouped, critical, high, len(findings), brd_results)

        html = markdown.markdown(md, extensions=["tables", "fenced_code"])
        
        # Save as Markdown instead of PDF for now
        out_path = Path(output).resolve()
        if out_path.suffix == ".pdf":
            out_path = out_path.with_suffix(".md")
            
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(md)

        console.print(f"   ↳ ✅ [bold green]Report saved to: {out_path.name}[/bold green]")
    except Exception as e:
        console.print(f"\n💥 [bold red]Report Generation Failure:[/bold red] {e}")
        raise typer.Exit(1)


def _risk_label(count: int) -> str:
    """Map a dependant count to a Rich-formatted risk label."""
    if count >= 10:
        return "[red]CRITICAL risk[/red]"
    if count >= 5:
        return "[yellow]HIGH risk[/yellow]"
    if count >= 2:
        return "[blue]MEDIUM risk[/blue]"
    return "[dim]LOW[/dim]"


def _status_color(status: str) -> str:
    """Map a BRD requirement status to a CSS colour name."""
    if status == "MET":
        return "green"
    if status == "NOT_MET":
        return "red"
    return "orange"


def _build_report_markdown(
    grouped: dict, critical: int, high: int, total: int, brd_results: list
) -> str:
    """Build the full Markdown document for the PDF report."""
    md = f"""# \U0001f6e1\ufe0f CodeVigil Audit Report

## \U0001f4ca Scan Metrics
- **CRITICAL Issues:** {critical}
- **HIGH Issues:** {high}
- **Total Issues Found:** {total}

---

## \U0001f4c1 Detailed Findings by File
"""
    for path, issues in grouped.items():
        md += f"\n### \U0001f4c4 `{path}`\n"
        for issue in issues:
            color = "red" if issue["severity"] in ("CRITICAL", "HIGH") else "black"
            md += (
                f"#### <span style='color:{color}'>[{issue['severity']}]</span> "
                f"{issue['title']}\n"
                f"- **Category:** {issue['category']} | **Impact:** {issue['impact_scope']}\n\n"
                f"**Description:**\n{issue['description']}\n\n"
                f"**Suggested Fix:**\n```\n{issue['suggestion']}\n```\n\n"
            )
        md += "---\n"

    if brd_results:
        md += "\n## \u2696\ufe0f Business Requirements (BRD) Verification\n\n"
        for req in brd_results:
            color = _status_color(req["status"])
            md += (
                f"### Req #{req['id']}: "
                f"<span style='color:{color}'>[{req['status']}]</span>\n"
                f"**Requirement:** {req['requirement']}\n\n"
                f"**Evidence:**\n```text\n{req['evidence']}\n```\n\n---\n"
            )

@app.command()
def costs(days: int = 30, breakdown: bool = False):
    """
    PHASE D: Display the CodeVigil Cost Optimization Dashboard.
    Shows spend breakdown, cache hit rates, and model efficiency.
    """
    from codevigil.core.cost_monitor import CostMonitor
    from rich.panel import Panel
    from rich.columns import Columns
    
    monitor = CostMonitor()
    report = monitor.get_daily_report(days)

    console.print()
    console.print(Panel(
        f"[bold cyan]CodeVigil Cost & Optimization Dashboard[/bold cyan] (Last {days} days)",
        expand=False, border_style="cyan"
    ))

    # AUDIT D1 metrics
    metrics = [
        Panel(f"[bold white]Total Scans[/]\n[green]{report['total_scans']}[/]", title="Utilization"),
        Panel(f"[bold white]Total Spend[/]\n[red]${report['total_cost_usd']:.2f}[/]", title="Spend"),
        Panel(f"[bold white]Avg/Scan[/]\n[yellow]${report['avg_cost_per_scan']:.2f}[/]", title="Efficiency"),
        Panel(f"[bold white]Cache Hit Rate[/]\n[cyan]{report['cache_hit_rate']*100:.1f}%[/]", title="Savings"),
    ]
    console.print(Columns(metrics))

    # Model breakdown
    table = Table(title="Spend by Model", box=box.SIMPLE)
    table.add_column("Model", style="cyan")
    table.add_column("Calls", justify="right")
    table.add_column("Cost (USD)", justify="right", style="red")
    for model, data in report["by_model"].items():
        table.add_row(model, str(data["calls"]), f"${data['cost']:.4f}")
    console.print(table)

    # Recommendations
    if report["recommendations"]:
        console.print("\n[bold yellow]💡 Optimization Recommendations:[/bold yellow]")
        for rec in report["recommendations"]:
            console.print(f"  • {rec}")
    console.print()

# Entrypoint

@app.command()
def serve(
    host: str = "0.0.0.0",
    port: int = 8000,
    workers: int = 2
):
    """Start the CodeVigil webhook server for GitHub integration."""
    import uvicorn
    console.print(f"[green]CodeVigil Webhook Server[/green]")
    console.print(f"Listening on http://{host}:{port}/webhook/github")
    console.print("Configure GitHub webhook to point here.")
    uvicorn.run(
        "codevigil.server.webhook_server:app",
        host=host, port=port, workers=workers
    )

if __name__ == "__main__":
    app()