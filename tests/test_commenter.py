"""
tests/test_commenter.py — Unit tests for QualityGateConfig and GitHubCommenter logic.

Covers:
  - CRITICAL findings block (conclusion=failure)
  - HIGH-only findings do NOT block (conclusion=neutral)
  - No findings → success
  - block_on_high=True overrides
  - max_high_before_block threshold
  - should_block() returns correct reasons
"""

import pytest
from unittest.mock import MagicMock, patch

from codevigil.plugins.pr_reviewer.config.quality_gate import QualityGateConfig
from codevigil.plugins.pr_reviewer.engines.base import Finding


# ─────────────────────────────────────────────────────────────────────────────
# Helpers — build mock Finding objects
# ─────────────────────────────────────────────────────────────────────────────

def make_finding(severity: str) -> MagicMock:
    f = MagicMock(spec=Finding)
    f.severity = MagicMock()
    f.severity.value = severity
    return f


def findings(*severities: str) -> list:
    return [make_finding(s) for s in severities]


# ─────────────────────────────────────────────────────────────────────────────
# QualityGateConfig.conclusion()
# ─────────────────────────────────────────────────────────────────────────────

class TestQualityGateConclusion:

    def test_critical_finding_returns_failure(self):
        gate = QualityGateConfig(block_on_critical=True)
        assert gate.conclusion(findings("critical")) == "failure"

    def test_high_only_returns_neutral_by_default(self):
        gate = QualityGateConfig()
        assert gate.conclusion(findings("high")) == "neutral"

    def test_medium_only_returns_neutral(self):
        gate = QualityGateConfig()
        assert gate.conclusion(findings("medium")) == "neutral"

    def test_low_only_returns_success(self):
        gate = QualityGateConfig()
        assert gate.conclusion(findings("low")) == "success"

    def test_no_findings_returns_success(self):
        gate = QualityGateConfig()
        assert gate.conclusion([]) == "success"

    def test_block_on_high_true_returns_failure(self):
        gate = QualityGateConfig(block_on_high=True)
        assert gate.conclusion(findings("high")) == "failure"

    def test_mixed_critical_high_returns_failure(self):
        gate = QualityGateConfig()
        assert gate.conclusion(findings("critical", "high", "medium")) == "failure"


# ─────────────────────────────────────────────────────────────────────────────
# QualityGateConfig.should_block()
# ─────────────────────────────────────────────────────────────────────────────

class TestQualityGateShouldBlock:

    def test_critical_blocks_with_reason(self):
        gate = QualityGateConfig(block_on_critical=True)
        should, reason = gate.should_block(findings("critical"))
        assert should is True
        assert "CRITICAL" in reason

    def test_high_does_not_block_by_default(self):
        gate = QualityGateConfig()
        should, reason = gate.should_block(findings("high"))
        assert should is False
        assert reason == ""

    def test_max_high_threshold_triggers_block(self):
        gate = QualityGateConfig(max_high_before_block=3)
        # 4 HIGH findings exceeds the threshold of 3
        should, reason = gate.should_block(findings("high", "high", "high", "high"))
        assert should is True
        assert "threshold" in reason

    def test_max_high_threshold_not_triggered_at_limit(self):
        gate = QualityGateConfig(max_high_before_block=3)
        # Exactly 3 HIGH findings — does NOT exceed threshold
        should, _ = gate.should_block(findings("high", "high", "high"))
        assert should is False

    def test_max_high_zero_disables_secondary_guard(self):
        gate = QualityGateConfig(max_high_before_block=0)
        # Even many HIGH findings don't block when guard is disabled
        should, _ = gate.should_block(findings(*["high"] * 20))
        assert should is False

    def test_block_on_critical_false_ignores_critical(self):
        gate = QualityGateConfig(block_on_critical=False, block_on_high=False, max_high_before_block=0)
        should, _ = gate.should_block(findings("critical", "critical"))
        assert should is False

    def test_no_findings_does_not_block(self):
        gate = QualityGateConfig()
        should, _ = gate.should_block([])
        assert should is False


# ─────────────────────────────────────────────────────────────────────────────
# check_name propagates correctly
# ─────────────────────────────────────────────────────────────────────────────

class TestQualityGateCheckName:

    def test_default_check_name(self):
        gate = QualityGateConfig()
        assert gate.check_name == "CodeVigil PR Review"

    def test_custom_check_name(self):
        gate = QualityGateConfig(check_name="My Custom Check")
        assert gate.check_name == "My Custom Check"
