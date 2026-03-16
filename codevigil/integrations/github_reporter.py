"""
codevigil/integrations/github_reporter.py — Post PR review comments to GitHub.
"""

import sys
from github import Github
from rich.console import Console
from codevigil.core.schemas import ScanResult, Finding

console = Console()

class GitHubReporter:
    def __init__(self, token: str, repo_name: str, pr_number: int):
        self._gh = Github(token)
        self._repo = self._gh.get_repo(repo_name)
        self._pr = self._repo.get_pull(pr_number)

    def post_review(self, scan_result: ScanResult, commit_sha: str) -> None:
        """
        Posts all findings as a single GitHub PR Review with 
        inline comments. Falls back to issue comment if review API fails.
        """
        try:
            comments = self._build_review_comments(
                scan_result.findings, commit_sha
            )
            summary = self._build_summary_body(scan_result)
            
            # Post as a single atomic review
            # Note: We use 'COMMENT' event, but we'll also update the Check Run status if possible
            self._pr.create_review(
                commit_id=commit_sha,
                body=summary,
                event="COMMENT",  # not APPROVE or REQUEST_CHANGES
                comments=comments
            )

            # Update Check Run status (Quality Gate)
            self._update_check_run(scan_result, commit_sha)

        except Exception as e:
            # Fallback: post summary as plain issue comment
            console.print(f"[yellow]Review API failed ({e}), "
                          f"falling back to summary comment[/yellow]", 
                          file=sys.stderr)
            try:
                self._pr.create_issue_comment(
                    self._build_summary_body(scan_result)
                )
            except Exception as e2:
                console.print(f"[red]GitHub posting completely failed: {e2}[/red]",
                               file=sys.stderr)

    def _update_check_run(self, scan_result: ScanResult, commit_sha: str) -> None:
        """Updates the GitHub Check Run status to reflect scan results."""
        try:
            conclusion = self._get_conclusion(scan_result)
            summary = self._build_check_summary(scan_result)
            
            # Check if we can create a check run (requires 'checks' permission)
            # Find existing check run for CodeVigil or create new
            self._repo.create_check_run(
                name="CodeVigil Security Audit",
                head_sha=commit_sha,
                status="completed",
                conclusion=conclusion,
                output={
                    "title": "CodeVigil Scan Results",
                    "summary": summary
                }
            )
        except Exception as e:
            console.print(f"[yellow]Failed to update Check Run: {e}[/yellow]")

    def _get_conclusion(self, scan_result: ScanResult) -> str:
        """
        Returns GitHub Check Run conclusion based on finding severity.
        Both CRITICAL and HIGH findings block the merge (failure).
        No HIGH/CRITICAL → 'success'
        """
        if scan_result.status != "complete":
            return "cancelled"
        
        severities = {getattr(f, "severity", "LOW").upper() for f in scan_result.findings}
        
        if "CRITICAL" in severities or "HIGH" in severities:
            return "failure"
        else:
            return "success"

    def _build_check_summary(self, scan_result: ScanResult) -> str:
        counts = {"CRITICAL": 0, "HIGH": 0, "MEDIUM": 0, "LOW": 0}
        for f in scan_result.findings:
            sev = getattr(f, "severity", "LOW").upper()
            counts[sev] = counts.get(sev, 0) + 1
        
        lines = [
            f"🔴 Critical: {counts['CRITICAL']}",
            f"🟠 High:     {counts['HIGH']}",
            f"🟡 Medium:   {counts['MEDIUM']}",
            f"🟢 Low:      {counts['LOW']}",
            f"",
            f"Files analyzed: {scan_result.files_analyzed}",
            f"Duration: {scan_result.duration_seconds:.1f}s",
        ]
        if counts["CRITICAL"] > 0:
            lines.append("")
            lines.append("❌ This PR has CRITICAL findings and cannot be merged.")
        
        return "\n".join(lines)

    def _build_review_comments(self, findings: list[Finding], commit_sha: str) -> list[dict]:
        from pathlib import Path
        project_root = Path.cwd()
        
        comments = []
        for finding in findings:
            if not getattr(finding, "file_path", None):
                continue
                
            p = Path(finding.file_path)
            if p.is_absolute():
                try:
                    p = p.relative_to(project_root)
                except ValueError:
                    continue
                    
            comments.append({
                "path": str(p),
                "line": max(1, finding.line_start),
                "body": self._format_finding(finding)
            })
        return comments

    def _build_summary_body(self, scan_result: ScanResult) -> str:
        s_crit = sum(1 for f in scan_result.findings if getattr(f, "severity", "").upper() == "CRITICAL")
        s_high = sum(1 for f in scan_result.findings if getattr(f, "severity", "").upper() == "HIGH")
        s_med = sum(1 for f in scan_result.findings if getattr(f, "severity", "").upper() == "MEDIUM")
        s_low = sum(1 for f in scan_result.findings if getattr(f, "severity", "").upper() == "LOW")
        
        # BRD
        met = sum(1 for r in scan_result.brd_requirements if getattr(r, "status", "") == "MET")
        partial = sum(1 for r in scan_result.brd_requirements if getattr(r, "status", "") == "PARTIAL")
        not_met = sum(1 for r in scan_result.brd_requirements if getattr(r, "status", "") == "NOT_MET")
        
        contested = [f for f in scan_result.findings if getattr(f, "contested", False)]
        contested_count = len(contested)
        
        contested_list = ""
        for f in contested:
            contested_list += f"- `{f.file_path}:{f.line_start}` — {f.title}\n"
            
        style = getattr(scan_result, "style", "balanced")
        
        return f"""## 🔍 CodeVigil Review

| Severity | Count |
|----------|-------|
| 🔴 Critical | {s_crit} |
| 🟠 High | {s_high} |
| 🟡 Medium | {s_med} |
| 🟢 Low | {s_low} |

**Review Style:** {style} | **Files Analyzed:** {scan_result.files_analyzed}

### BRD Traceability
✅ {met} MET  ⚠️ {partial} PARTIAL  ❌ {not_met} NOT MET

### ⚠️ Requires Human Review ({contested_count} contested findings)
{contested_list}

<details>
<summary>Scan Details</summary>

- **Duration:** {scan_result.duration_seconds:.2f}s
- **Session:** {scan_result.session_id}  
- **Exit Code:** {scan_result.exit_code}
</details>"""

    def _format_finding(self, finding: Finding) -> str:
        """
        Format a single finding for an inline comment.
        """
        return f"""**[{getattr(finding, "severity", "LOW").upper()}] {getattr(finding, "agent", "System")}**
{finding.description}

💡 **Fix:** {finding.remediation}

*Confidence: {int(getattr(finding, "confidence", 0.9) * 100)}% | CodeVigil*"""
