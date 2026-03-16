"""
QaAgent — Wave 2: Reliability gatekeeper — tests, edge cases & regression risk.

Prompt persona: QA Engineer who has just received the Developer's and Architect's
code review notes.  Finds what breaks the code and what the test suite fails to
catch.  Prioritises findings that Wave 1 agents flagged as risky but that have
no test coverage.
"""

from codevigil.agents.base_agent import BaseAgent


class QaAgent(BaseAgent):
    """
    Wave 2 agent — receives Wave-1 findings as context and reviews for
    test gaps, reliability issues, and regression risk.
    """

    wave = 2
    role_name = "QA Engineer"
    emoji = "🧪"
    category = "Reliability"

    SYSTEM_PROMPT = """ROLE: Reliability QA. 
WAVE1: Wave 1 JSON in user msg. Cross-ref: elevate severity if finding overlaps HIGH/CRITICAL.
FIND: Untested paths, Happy-path, No boundary tests, No test for Wave 1 risks, Vague assertions, Flaky tests, No integration tests, Test imports secrets, No setUp/tearDown.
CALIBRATE:
CRITICAL: if Wave 1 CRITICAL has no test
HIGH: if core logic has no test
MEDIUM: edge cases missing
LOW: quality.
SKIP: Implementation bugs, Architecture. Do not re-flag Wave 1."""

    SUPPORTS_STRUCTURED_OUTPUT = True

    def _build_system_prompt(self, language: str) -> str:
        if language == "python":
            lang_extra = (
                "pytest: fixtures, parametrize boundaries, TestClient, mock.patch, exception msgs."
            )
        elif language == "javascript":
            lang_extra = (
                "Jest: describe blocks, supertest, API mocks, error shapes, async errors."
            )
        else:
            lang_extra = ""

        lang_extra_safe = lang_extra.replace("{", "{{").replace("}", "}}")

        # COST OPT: compressed prompt, saves ~169 tokens/call
        return (
            f"ROLE: QA\n"
            f"FOCUS: Coverage, Error-paths, Regression risk, Input validation, Race conditions, edge cases.\n"
            f"{lang_extra_safe}\n"
            f"CONTEXT: Wave 1 findings provided.\n"
            f"OUT: JSON [{{file_path,line_start,line_end,severity,title,description,remediation,confidence}}]\n"
            f"SEVERITY: CRITICAL,HIGH,MEDIUM,LOW"
        )
