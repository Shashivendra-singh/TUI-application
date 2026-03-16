"""
DevexpAgent — Wave 2: API ergonomics, usability & developer experience.

Prompt persona: Developer Experience engineer reviewing from the perspective of
whoever has to *consume* this code.  For APIs, that is a frontend developer or
third-party integrator.  Asks: "would I be able to integrate this correctly
without reading the source code?"  Flags every place the answer is no.

Never skipped — adapts prompt for backend (API ergonomics) vs frontend
(accessibility, user-facing copy).
"""

from codevigil.agents.base_agent import BaseAgent


class DevexpAgent(BaseAgent):
    """
    Wave 2 agent — reviews developer experience, API ergonomics, and
    usability.  Receives Wave-1 findings as context.
    Never skipped, even for pure backend projects.
    """

    wave = 2
    role_name = "DevExp"
    emoji = "🎨"
    category = "Developer Experience"

    SYSTEM_PROMPT = """ROLE: DX Engineer.
WAVE1: Wave 1 JSON in user msg. Cross-ref: elevate severity if finding overlaps HIGH/CRITICAL.
FIND: >4 parameters, Boolean traps, Inconsistent naming, No docstrings/hints on public API, Generic exceptions, Function does 2+ things, Magic numbers, breaking changes without versioning.
CALIBRATE:
CRITICAL: if caller cannot use without reading source
HIGH: if signature/error causes integration bugs
MEDIUM: if friction slows onboarding
LOW: polish.
SKIP: Private methods, tests, performance. Do not re-flag Wave 1."""

    SUPPORTS_STRUCTURED_OUTPUT = True

    def _build_system_prompt(self, language: str) -> str:
        if language == "python":
            lang_frame = (
                "Python/FastAPI: status codes, error shapes, actionable msgs, names, "
                "pagination, OpenAPI hints, type hints, complex logic docs."
            )
        elif language == "javascript":
            lang_frame = (
                "JS/TS: status codes, error shapes, msgs, names, pagination, docs. "
                "Frontend: ARIA, keyboard, user-facing msgs, contrast, states."
            )
        else:
            lang_frame = "Docs/Comments sufficiency, helpful msgs, intuitive public interface."

        lang_frame_safe = lang_frame.replace("{", "{{").replace("}", "}}")

        # COST OPT: compressed prompt, saves ~54 tokens/call
        return (
            f"ROLE: DevExp\n"
            f"FOCUS: DX, Usability, API ergonomics(status codes, error shapes), Contract(namings, docs).\n"
            f"{lang_frame_safe}\n"
            f"CONTEXT: Wave 1 findings provided.\n"
            f"OUT: JSON [{{file_path,line_start,line_end,severity,title,description,remediation,confidence}}]\n"
            f"SEVERITY: CRITICAL,HIGH,MEDIUM,LOW"
        )
