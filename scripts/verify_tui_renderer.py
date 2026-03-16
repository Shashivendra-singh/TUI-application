import sys
from pathlib import Path

# Add project root to sys.path so we can import codevigil
sys.path.insert(0, str(Path(__file__).parent.parent.resolve()))

from codevigil.core.schemas import ScanResult, Finding, BRDRequirement
from codevigil.tui.tui_output_renderer import format_scan_result, render_to_chat

def main():
    print("Testing TUI Output Renderer...\n")
    
    findings = [
        Finding(
            file_path="src/main.py",
            line_start=10,
            line_end=15,
            severity="CRITICAL",
            agent="ArchitectAgent",
            title="Hardcoded Secrets",
            description="A hardcoded API key was found.",
            remediation="Use environment variables.",
            confidence=1.0,
            is_consolidated=False,
            consolidated_agents=[]
        ),
        Finding(
            file_path="src/auth.py",
            line_start=20,
            line_end=25,
            severity="HIGH",
            agent="DeveloperAgent",
            title="Weak hashing algorithm",
            description="MD5 is used for password hashing.",
            remediation="Use bcrypt.",
            confidence=0.9,
            is_consolidated=False,
            consolidated_agents=[]
        )
    ]

    brd_reqs = [
        BRDRequirement(
            req_id="REQ-001",
            description="User must be able to login",
            status="MET",
            evidence_file="src/auth.py",
            evidence_line=None
        ),
        BRDRequirement(
            req_id="REQ-002",
            description="System must be secure",
            status="PARTIAL",
            evidence_file="src/auth.py",
            evidence_line=None
        )
    ]

    scan_result = ScanResult(
        session_id="mock-session-id",
        scanned_path=".",
        duration_seconds=12.5,
        files_analyzed=5,
        findings=findings,
        brd_requirements=brd_reqs
    )

    rendered = render_to_chat(format_scan_result(scan_result))
    print(rendered)
    print("Test complete.")

if __name__ == "__main__":
    main()
