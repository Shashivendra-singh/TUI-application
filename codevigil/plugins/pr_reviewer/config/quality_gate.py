"""
config/quality_gate.py — AI Quality Gate configuration.

Controls when CodeVigil's GitHub Check Run blocks a PR merge by setting
conclusion="failure". By default, only CRITICAL findings block merges.
HIGH findings are informational (conclusion="neutral").
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class QualityGateConfig:
    """
    Controls the PR blocking behaviour of the CodeVigil Check Run.

    GitHub only blocks a PR merge when the Check Run conclusion is "failure"
    AND the check is listed as "Required" in branch protection rules.

    Attributes
    ----------
    block_on_critical : bool
        Block merge if any CRITICAL severity findings are found. Default True.
    block_on_high : bool
        Also block merge if HIGH severity findings are found. Default False.
    max_high_before_block : int
        If block_on_high is False, still block when the HIGH count exceeds
        this threshold (prevents a pile-up of HIGHs slipping through).
        Set to 0 to disable this secondary guard. Default 5.
    check_name : str
        Name of the GitHub Check Run as it appears in the PR checks list.
        Must match the name added to the required status checks in branch
        protection settings.
    """

    block_on_critical: bool = True
    block_on_high: bool = False
    max_high_before_block: int = 5
    check_name: str = "CodeVigil PR Review"

    def should_block(self, findings: list) -> tuple[bool, str]:
        """
        Determine whether the Check Run should block the PR merge.

        Parameters
        ----------
        findings : list[Finding]
            All findings from the review pipeline.

        Returns
        -------
        (block: bool, reason: str)
            block  — True if conclusion should be "failure"
            reason — human-readable explanation for the check summary
        """
        critical = [f for f in findings if f.severity.value == "critical"]
        high = [f for f in findings if f.severity.value == "high"]

        if self.block_on_critical and critical:
            return True, (
                f"❌ **{len(critical)} CRITICAL finding(s)** — merge blocked. "
                f"Fix all CRITICAL issues before merging."
            )

        if self.block_on_high and high:
            return True, (
                f"❌ **{len(high)} HIGH finding(s)** — merge blocked "
                f"(block_on_high=True)."
            )

        if self.max_high_before_block > 0 and len(high) > self.max_high_before_block:
            return True, (
                f"❌ **{len(high)} HIGH findings** exceed the threshold of "
                f"{self.max_high_before_block} — merge blocked."
            )

        return False, ""

    def conclusion(self, findings: list) -> str:
        """
        Return the GitHub Check Run conclusion string.

        Values:
          "failure"  → blocks merge (if check is required)
          "neutral"  → visible warning, does NOT block
          "success"  → green tick, all clear
        """
        should_block, _ = self.should_block(findings)
        if should_block:
            return "failure"

        high = [f for f in findings if f.severity.value == "high"]
        medium = [f for f in findings if f.severity.value == "medium"]

        if high or medium:
            return "neutral"   # informational — does not block

        return "success"
