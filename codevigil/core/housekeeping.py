import os
import shutil
from pathlib import Path
from rich.console import Console

console = Console()

def cleanup_workspace(project_root: Path):
    """
    Organizes the workspace by moving artifacts and documentation to dedicated folders.
    """
    reports_dir = project_root / "reports"
    docs_dir = project_root / "docs"
    scripts_dir = project_root / "scripts"

    reports_dir.mkdir(exist_ok=True)
    docs_dir.mkdir(exist_ok=True)
    scripts_dir.mkdir(exist_ok=True)

    # 1. Move Reports
    report_patterns = [
        "codevigil_report_*", 
        "codevigil_report.pdf", 
        "codevigil_report.md", 
        "codevigil_report.json",
        "hallucinations_filtered.json", 
        "project_intelligence_report.md"
    ]
    for pattern in report_patterns:
        for f in project_root.glob(pattern):
            if f.is_file():
                try:
                    shutil.move(str(f), str(reports_dir / f.name))
                except Exception as e:
                    console.print(f"[yellow]Skipped moving {f.name}: {e}[/yellow]")

    # 2. Move Docs
    for f in project_root.glob("*.docx"):
        try:
            shutil.move(str(f), str(docs_dir / f.name))
        except Exception as e:
            console.print(f"[yellow]Skipped moving {f.name}: {e}[/yellow]")

    # 3. Move Scripts (test_*.py in root)
    for f in project_root.glob("test_*.py"):
        try:
            shutil.move(str(f), str(scripts_dir / f.name))
        except Exception as e:
            console.print(f"[yellow]Skipped moving {f.name}: {e}[/yellow]")

    # 4. Cleanup pycache
    for pycache in project_root.rglob("__pycache__"):
        try:
            shutil.rmtree(pycache)
        except Exception:
            pass

    console.print("   ↳ [bold green]Housekeeping complete: Workspace organized.[/bold green]")
