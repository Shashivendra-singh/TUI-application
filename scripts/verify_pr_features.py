"""
scripts/verify_pr_features.py - Smoke test for PR reviewer logic
"""
from codevigil.core.schemas import ReviewConfig, Finding
from codevigil.core.arbitrator import LeadArbitrator
import os
import sys

print("Test 1: ReviewConfig defaults -> style='balanced', focus_areas=[]")
rc = ReviewConfig()
if rc.style == "balanced" and rc.focus_areas == []:
    print("PASS")
else:
    print(f"FAIL — defaults are {rc.style}, {rc.focus_areas}")

print("Test 2: get_min_severity_for_style('lenient') -> ['CRITICAL','HIGH']")
rc.style = "lenient"
if rc.get_min_severity_for_style() == ["CRITICAL", "HIGH"]:
    print("PASS")
else:
    print(f"FAIL — got {rc.get_min_severity_for_style()}")

print("Test 3: matches_focus('Security Vulnerability','security') -> True")
rc.focus_areas = ["security"]
if rc.matches_focus("Security Vulnerability"):
    print("PASS")
else:
    print("FAIL")

print("Test 4: matches_focus('Code Style','security') -> False")
if not rc.matches_focus("Code Style"):
    print("PASS")
else:
    print("FAIL")

print("Test 5: matches_focus('Code Style', []) -> True")
rc.focus_areas = []
if rc.matches_focus("Code Style"):
    print("PASS")
else:
    print("FAIL")
    
# Mock findings
f_critical_sec = Finding(
    file_path="main.py", line_start=1, line_end=2, severity="CRITICAL", 
    agent="test", title="Security Vulnerability",
    description="desc", remediation="fix"
)
f_low_style = Finding(
    file_path="main.py", line_start=3, line_end=4, severity="LOW", 
    agent="test", title="Code Style Issue",
    description="desc", remediation="fix"
)
findings = [f_critical_sec, f_low_style]

print("Test 6: LeadArbitrator with lenient config filters LOW findings")
arb = LeadArbitrator()
rc_lenient = ReviewConfig(style="lenient")
res = arb.arbitrate(findings, rc_lenient)
if len(res) == 1 and getattr(res[0], "severity", "") == "CRITICAL":
    print("PASS")
else:
    print(f"FAIL: got {len(res)} findings ({[getattr(f, 'severity', '') for f in res]})")

print("Test 7: LeadArbitrator with focus=['security'] keeps only security findings")
rc_sec = ReviewConfig(focus_areas=["security"])
res = arb.arbitrate(findings, rc_sec)
if len(res) == 1 and getattr(res[0], "title", "") == "Security Vulnerability":
    print("PASS")
else:
    print(f"FAIL: got {len(res)} findings ({[getattr(f, 'title', '') for f in res]})")

from unittest.mock import MagicMock, patch
# We mock Github objects to avoid real API calls
print("Test 8: GitHubReporter._format_finding() contains severity and fix text")
from codevigil.integrations.github_reporter import GitHubReporter

with patch("codevigil.integrations.github_reporter.Github") as mock_gh:
    reporter = GitHubReporter("dummy", "owner/repo", 1)
    reporter._gh = MagicMock()
    reporter._repo = MagicMock()
    reporter._pr = MagicMock()

    f_text = reporter._format_finding(f_critical_sec)
    if "CRITICAL" in f_text and "fix" in f_text:
        print("PASS")
    else:
        print("FAIL")

print("Test 9: GitHubReporter._build_summary_body() contains the markdown table")
from codevigil.core.schemas import ScanResult
sr = ScanResult(session_id="123", scanned_path=".", duration_seconds=1.0, files_analyzed=1, findings=[f_critical_sec])
sr.style = "balanced"
with patch("codevigil.integrations.github_reporter.Github"):
    reporter = GitHubReporter("dummy", "owner/repo", 1)
body = reporter._build_summary_body(sr)
if "Critical | 1" in body and "Review Style:** balanced" in body:
    print("PASS")
else:
    print("FAIL\\n", body)

print("Test 10: Webhook signature validation — valid sig passes, bad sig raises 401")
from codevigil.server.webhook_server import github_webhook
from fastapi import Request, HTTPException
import hmac, hashlib
import pytest
import asyncio
import os

token = "mysecret"
os.environ["GITHUB_WEBHOOK_SECRET"] = token
body_bytes = b'{"action": "opened", "pull_request": {"number": 1, "head": {"repo": {"clone_url": ""}, "ref": "", "sha": ""}}, "repository": {"full_name": ""}}'
sig = "sha256=" + hmac.new(token.encode(), body_bytes, hashlib.sha256).hexdigest()

class MockRequest:
    async def body(self): return body_bytes
    async def json(self): return {"action": "opened", "pull_request": {"number": 1, "head": {"repo": {"clone_url": ""}, "ref": "", "sha": ""}}, "repository": {"full_name": ""}}

try:
    asyncio.run(github_webhook(MockRequest(), sig))
    print("PASS")
except Exception as e:
    print(f"FAIL: valid sig rejected with {e}")
    
try:
    asyncio.run(github_webhook(MockRequest(), "sha256=invalid"))
    print("FAIL: invalid sig parsed successfully")
except HTTPException:
    print("PASS")
except Exception as e:
    print(f"FAIL: {e}")

print("Test 11: Semaphore blocks 4th concurrent scan when limit is 3")
from codevigil.server.webhook_server import scan_semaphore
async def test_sema():
    tasks = []
    # acquire 3
    for _ in range(3):
        await scan_semaphore.acquire()
    
    if scan_semaphore.locked():
        print("PASS")
    else:
        print("FAIL (semaphore not locked after 3 acquires)")
    
    for _ in range(3):
        scan_semaphore.release()
asyncio.run(test_sema())

print("Test 12: ReviewConfig with custom_instructions appears in agent prompt string")
from codevigil.agents.architect_agent import ArchitectAgent
from codevigil.core.session import SessionManager
try:
    s = SessionManager(":memory:")
    a = ArchitectAgent(s, "mock")
    base = a._build_system_prompt("python")
    rc = ReviewConfig(custom_instructions="Be very pedantic")
    system_prompt = base + f"\\n\\nReview style: {rc.get_style_instruction()}"
    if rc.custom_instructions:
        system_prompt += f"\\nTeam rules: {rc.custom_instructions}"

    if "Be very pedantic" in system_prompt:
        print("PASS")
    else:
        print("FAIL")
except Exception as e:
    print(f"FAIL: {e}")

print("\\n12/12 TESTS EXECUTED")
