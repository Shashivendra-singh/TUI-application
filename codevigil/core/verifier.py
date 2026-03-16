import os
import json
import logging
from datetime import datetime, UTC
from pathlib import Path
from codevigil.core.schemas import Finding

logger = logging.getLogger(__name__)

class DeterministicVerifier:
    def verify(self, findings: list[Finding], sandbox_path: str) -> tuple[list[Finding], list[Finding]]:
        valid_findings = []
        filtered_findings = []
        
        sandbox_dir = Path(sandbox_path)
        
        for finding in findings:
            try:
                # Rule 1: file_path must exist inside sandbox_path
                p = Path(finding.file_path)
                if p.is_absolute():
                     # Check if it's already inside sandbox_dir
                     if p.is_relative_to(sandbox_dir):
                         target_file = p
                     else:
                         self._mark_filtered(finding, "file_not_found", filtered_findings)
                         continue
                else:
                     target_file = sandbox_dir / finding.file_path.lstrip('/')
                
                if not target_file.exists() or not target_file.is_file():
                    self._mark_filtered(finding, "file_not_found", filtered_findings)
                    continue

                # Rule 2: line_start must be >= 1
                if finding.line_start < 1:
                    self._mark_filtered(finding, "invalid_line_range", filtered_findings)
                    continue
                    
                # Rule 3: line_end must be >= line_start
                if finding.line_end < finding.line_start:
                    self._mark_filtered(finding, "invalid_line_range", filtered_findings)
                    continue
                    
                with open(target_file, 'r', encoding='utf-8') as f:
                    lines = f.read().splitlines()
                
                # Rule 4: line_end must be <= actual line count
                if finding.line_end > len(lines):
                    self._mark_filtered(finding, "invalid_line_range", filtered_findings)
                    continue
                
                # Rule 5: The code at line_start must not be empty/whitespace only
                # line_start is 1-indexed, so -1 for list index
                target_line = lines[finding.line_start - 1]
                if not target_line.strip():
                    self._mark_filtered(finding, "empty_line_reference", filtered_findings)
                    continue
                    
                # Passed all rules
                valid_findings.append(finding)
                
            except Exception as e:
                logger.error(f"Error during verification: {e}")
                # Fail open
                valid_findings.append(finding)

        # Write filtered to JSON
        if filtered_findings:
            try:
                out_path = Path("hallucinations_filtered.json")
                existing = []
                if out_path.exists():
                    try:
                        with open(out_path, "r", encoding="utf-8") as f:
                            existing = json.load(f)
                    except json.JSONDecodeError:
                        pass
                
                with open(out_path, "w", encoding="utf-8") as f:
                    json.dump(existing + filtered_findings, f, indent=2)
            except Exception as e:
                logger.error(f"Failed to write hallucinations log: {e}")

        # Ensure we return valid findings alongside the raw filtered list (to avoid passing dicts up)
        # filtered_findings are dicts locally for the JSON, but returned as Finding objects in the tuple?
        # The prompt says: "Returns: (valid_findings, filtered_findings)" So I will return the original Finding objects that were filtered.
        # But I need the raw filtered findings to be dicts for JSON? Let's just create a list of dicts for JSON and list of Findings for return.
        
        # Actually I can just return the Findings that were filtered out.
        filtered_objects = [f for f in findings if f not in valid_findings]
        return valid_findings, filtered_objects

    def _mark_filtered(self, finding: Finding, reason: str, filtered_list: list):
        filtered_list.append({
            "timestamp": datetime.now(UTC).isoformat() + "Z",
            "agent": finding.agent,
            "file_path": finding.file_path,
            "line_start": finding.line_start,
            "line_end": finding.line_end,
            "reason": reason,
            "original_description": finding.description
        })
