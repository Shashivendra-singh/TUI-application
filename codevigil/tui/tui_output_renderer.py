"""
tui_output_renderer.py
Renders structured result objects as Rich renderables for the TUI chat panel.
CLI output is unchanged — this file is TUI-only.
"""

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text
from rich.columns import Columns
from rich import box
from rich.console import Group
from rich.rule import Rule

from codevigil.core.schemas import ScanResult, TriageResult, VerifyResult, ReportResult, Finding


def format_scan_result(result: ScanResult) -> Group:
    elements = []
    
    # 1. Header panel
    header_text = Text(justify="center")
    header_text.append("CODEVIGIL SCAN REPORT\n", style="bold cyan")
    header_text.append(f"Session: {result.session_id}\n", style="dim")
    header_text.append(f"Scanned: {result.scanned_path}  │  Duration: {int(result.duration_seconds // 60)}m {int(result.duration_seconds % 60)}s  │  Files: {result.files_analyzed}")
    elements.append(Panel(header_text, border_style="cyan", box=box.DOUBLE))
    
    # 2. Incomplete banner
    if result.status != "complete":
        failed = ", ".join(result.failed_agents) if result.failed_agents else "Unknown"
        elements.append(Panel(f"⚠️ SCAN INCOMPLETE: The following agents failed: {failed}", style="bold red"))
        
    # 3. BRD Traceability
    if result.brd_requirements:
        elements.append(Text("BRD TRACEABILITY", style="bold white"))
        elements.append(Rule(style="dim"))
        
        for req in result.brd_requirements:
            icon = "✅ MET" if req.status == "MET" else "⚠️  PARTIAL" if req.status == "PARTIAL" else "❌ NOT MET"
            color = "green" if req.status == "MET" else "yellow" if req.status == "PARTIAL" else "red"
            req_text = Text()
            req_text.append(f"  [{icon}]   ", style=color)
            req_text.append(f"[{req.req_id}] {req.description}", style="white")
            if req.evidence_file:
                req_text.append(f" → {req.evidence_file}", style="dim")
            elements.append(req_text)
        elements.append(Text("\n"))

    # 4. Findings
    critical = [f for f in result.findings if f.severity == "CRITICAL"]
    high = [f for f in result.findings if f.severity == "HIGH"]
    medium = [f for f in result.findings if f.severity == "MEDIUM"]
    low = [f for f in result.findings if f.severity == "LOW"]
    
    elements.append(Text(f"FINDINGS  ({len(result.findings)} total: {len(critical)} critical, {len(high)} high, {len(medium)} medium, {len(low)} low)", style="bold white"))
    elements.append(Rule(style="dim"))
    
    for f in critical:
        file_loc = f"{f.file_path}:{f.line_start}" if f.line_start else f.file_path
        elements.append(Text(f"  [CRITICAL] {file_loc}", style="bold red"))
        elements.append(Text(f"  Agent: {f.agent}", style="dim"))
        elements.append(Text(f"  {f.title} — {f.description}", style="white"))
        if f.remediation:
            elements.append(Text(f"  Fix: {f.remediation}\n", style="green"))
        else:
            elements.append(Text("\n"))

    for f in high:
        file_loc = f"{f.file_path}:{f.line_start}" if f.line_start else f.file_path
        elements.append(Text(f"  [HIGH] {file_loc}", style="bold yellow"))
        elements.append(Text(f"  Agent: {f.agent}", style="dim"))
        elements.append(Text(f"  {f.title} — {f.description}", style="white"))
        if f.remediation:
            elements.append(Text(f"  Fix: {f.remediation}\n", style="green"))
        else:
            elements.append(Text("\n"))
            
    if medium:
        elements.append(Text(f"  ⚡ {len(medium)} MEDIUM findings — see full report\n", style="yellow"))
    if low:
        elements.append(Text(f"  ⚡ {len(low)} LOW findings — see full report\n", style="green"))
        
    if not critical and not high and not medium and not low:
        elements.append(Text("  No findings!\n", style="bold green"))

    # 5. Agent summary table
    elements.append(Text("AGENT SUMMARY", style="bold white"))
    elements.append(Rule(style="dim"))
    
    agent_counts = {}
    for f in result.findings:
        if f.agent not in agent_counts:
            agent_counts[f.agent] = {"CRITICAL": 0, "HIGH": 0, "MEDIUM": 0, "LOW": 0}
        if f.severity in agent_counts[f.agent]:
            agent_counts[f.agent][f.severity] += 1
            
    for agent, counts in agent_counts.items():
        total = sum(counts.values())
        elements.append(Text(f"  {agent.ljust(15)} : {total} findings  ({counts['CRITICAL']} critical, {counts['HIGH']} high, {counts['MEDIUM']} medium, {counts['LOW']} low)"))
        
    elements.append(Text("\n"))
    
    # 6. Footer
    exit_color = "green" if result.exit_code == 0 else "red"
    elements.append(Text(f"SCAN COMPLETE  │  Exit code: {result.exit_code}", style=f"bold {exit_color}"))
    
    return Group(*elements)


def format_triage_result(result: TriageResult) -> Group:
    elements = []
    
    # 1. Header
    elements.append(Text(f"TRIAGE ANALYSIS — {result.scanned_path}", style="bold white"))
    elements.append(Rule(style="dim"))
    
    # 2. Table
    table = Table(box=box.MINIMAL, show_header=False)
    table.add_column("Risk")
    table.add_column("File")
    table.add_column("Metrics")
    
    sorted_files = sorted(result.files, key=lambda x: x.get("complexity_score", 0), reverse=True)
    
    high_count, med_count, low_count = 0, 0, 0
    for f in sorted_files:
        risk = f.get("risk_level", "LOW RISK")
        if risk == "HIGH RISK":
            color = "red"
            high_count += 1
        elif risk == "MEDIUM RISK":
            color = "yellow"
            med_count += 1
        else:
            color = "green"
            low_count += 1
            
        metrics = f"(complexity: {f.get('complexity_score', 0)}, deps: {f.get('dependency_count', 0)})"
        table.add_row(Text(f"  {risk}", style=f"bold {color}"), Text(f.get("path", "")), Text(metrics, style="dim"))
        
    elements.append(table)
    elements.append(Text("\n"))
    
    # 3. Footer summary
    elements.append(Text(f"  Total: {result.total_files} files  │  {high_count} high risk  │  {med_count} medium  │  {low_count} low"))
    
    # 4. Note
    elements.append(Text(f"  No LLM calls made. Run scan {result.scanned_path} for full audit.", style="dim"))
    
    return Group(*elements)


def format_verify_result(result: VerifyResult) -> Group:
    elements = []
    
    # 1. Header
    elements.append(Text(f"BRD VERIFICATION — {result.brd_file}", style="bold white"))
    elements.append(Rule(style="dim"))
    
    # 2. Table
    met_count, partial_count, not_met_count = 0, 0, 0
    for req in result.requirements:
        if req.status == "MET":
            icon, color = "✅ MET", "green"
            met_count += 1
        elif req.status == "PARTIAL":
            icon, color = "⚠️  PARTIAL", "yellow"
            partial_count += 1
        else:
            icon, color = "❌ NOT MET", "red"
            not_met_count += 1
            
        ev_str = f" → {req.evidence_file}" if req.evidence_file else " → No implementation found"
        if req.evidence_line:
            ev_str += f":{req.evidence_line}"
            
        req_text = Text()
        req_text.append(f"  {icon.ljust(11)} [{req.req_id}] {req.description}", style=color)
        req_text.append(ev_str, style="dim")
        elements.append(req_text)
        
    elements.append(Text("\n"))
    
    # 3. Summary footer
    elements.append(Text(f"  Result: {met_count} MET  │  {partial_count} PARTIAL  │  {not_met_count} NOT MET"))
    
    # 4. If any NOT MET
    if not_met_count > 0:
        elements.append(Text(f"  Blocking requirements missing: {not_met_count}", style="bold red"))
        
    return Group(*elements)


def format_report_result(result: ReportResult) -> Group:
    elements = []
    
    # 1. Header
    elements.append(Text(f"REPORT GENERATED — Session {result.session_id}", style="bold white"))
    elements.append(Rule(style="dim"))
    
    # 2. File paths panel
    paths_text = Text()
    paths_text.append("📄 Report saved:\n", style="bold")
    paths_text.append(f"   Markdown → {result.markdown_path}\n")
    paths_text.append(f"   JSON     → {result.json_path}\n\n")
    paths_text.append(f"   Open: cat {result.markdown_path}", style="dim")
    elements.append(Panel(paths_text, border_style="cyan"))
    elements.append(Text("\n"))
    
    # 3. Preview section
    findings_sorted = sorted(
        result.scan_result.findings,
        key=lambda f: 0 if f.severity == "CRITICAL" else 1 if f.severity == "HIGH" else 2
    )
    
    for f in findings_sorted[:3]:
        color = "red" if f.severity == "CRITICAL" else "yellow" if f.severity == "HIGH" else "green"
        file_loc = f"{f.file_path}:{f.line_start}" if f.line_start else f.file_path
        elements.append(Text(f"  [{f.severity}] {file_loc}", style=f"bold {color}"))
        elements.append(Text(f"  Agent: {f.agent}", style="dim"))
        elements.append(Text(f"  {f.title} — {f.description}", style="white"))
        if f.remediation:
            elements.append(Text(f"  Fix: {f.remediation}\n", style="green"))
        else:
            elements.append(Text("\n"))
            
    # 4. Remaining summary
    remaining = len(result.scan_result.findings) - 3
    if remaining > 0:
        elements.append(Text(f"  + {remaining} more findings in full report", style="dim"))
        
    return Group(*elements)


def render_to_chat(renderable, console: Console = None) -> str:
    from rich.console import Console
    import io
    
    try:
        # We manually render to a string to easily pass back into the TUI component
        # that expects Rich renderables or strings.
        if console is None:
            console = Console(file=io.StringIO(), force_terminal=True, color_system="standard")
        
        console.print(renderable)
        return console.file.getvalue()
    except Exception as e:
        return f"❌ Error rendering output: {e}"
