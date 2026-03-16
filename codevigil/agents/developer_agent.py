"""
DeveloperAgent — Wave 1: Peer code review for quality, correctness & clean code.

Prompt persona: Senior Developer doing a peer review before merge. Cares about
the person who maintains this code in 18 months.  Flags anything that will make
their life harder, confuse future contributors, or indicate the author didn't
understand the language deeply.
"""

from codevigil.agents.base_agent import BaseAgent

PYTHON_QUALITY_PATTERNS = """
PYTHON-SPECIFIC PATTERNS TO CHECK:
- Mutable default arguments: def f(x=[]) or def f(x={{}}) — shared across calls
- Bare except: clauses with no exception type — swallows all errors silently
- Using type(x) == SomeType instead of isinstance(x, SomeType)
- __init__ doing heavy work (I/O, network calls) instead of lazy loading
- Star imports: from module import * — pollutes namespace
- Shadowing built-ins: naming variables list, dict, id, type etc.
- Not using context managers for resources that support them (files, locks, db sessions)
- Returning None implicitly from functions that sometimes return a value
- Missing type hints on public function signatures
- Using dict where a dataclass/NamedTuple/TypedDict would be clearer"""

NODE_QUALITY_PATTERNS = """
NODE.JS / JAVASCRIPT / TYPESCRIPT PATTERNS TO CHECK:
- var declarations — use const or let instead
- == instead of === (loose equality allows type coercion bugs)
- Missing await on async function calls — silent no-op, returns Promise object
- Unhandled promise rejections: .then() without .catch(), or async without try/catch
- Callback hell — deeply nested callbacks that should be Promise chains or async/await
- any type in TypeScript — defeats the purpose of type safety
- console.log left in production code
- Synchronous operations that have async alternatives (fs.readFileSync in handlers etc.)
- Missing error handling in Express/NestJS route handlers"""


class DeveloperAgent(BaseAgent):
    """
    Wave 1 agent — peer code review focusing on SOLID principles, clean code,
    anti-patterns, and language-specific best practices.
    Runs independently (no context from other agents).
    """

    wave = 1
    role_name = "Developer"
    emoji = "👨‍💻"
    category = "Code Quality"

    SYSTEM_PROMPT = """ROLE: Senior Developer.
FIND: Null/None deref, Swallowed except, Mutable defaults, Unawaited Promise, Off-by-one, == vs is, Memory leaks, Lost stack trace, Race conditions, JS type coercion, float ==, open() no context, raw SQL/shell.
CALIBRATE:
CRITICAL: if corruption, crash, or exploit
HIGH: if wrong output user sees
MEDIUM: if exception gap (not user-visible)
LOW: code smell.
SKIP: Architecture, coverage, docs, performance (unless O(n2+)). Do not re-flag Wave 1."""

    SUPPORTS_STRUCTURED_OUTPUT = True

    def _build_system_prompt(self, language: str) -> str:
        if language == "python":
            lang_patterns = PYTHON_QUALITY_PATTERNS
        elif language == "javascript":
            lang_patterns = NODE_QUALITY_PATTERNS
        else:
            lang_patterns = ""

        lang_patterns_safe = lang_patterns.replace("{", "{{").replace("}", "}}")

        # COST OPT: compressed prompt logic matching ArchitectAgent's deep patterns
        return (
            f"ROLE: Senior Developer\n"
            f"FOCUS: SOLID(SRP, DRY), Clean Code(magic numbers, complexity), Naming, "
            f"Error Handling(exceptions), API Patterns(retries, timeouts).\n"
            f"{lang_patterns_safe}\n"
            f"OUT: JSON [{{file_path,line_start,line_end,severity,title,description,remediation,confidence}}]\n"
            f"SEVERITY: CRITICAL,HIGH,MEDIUM,LOW"
        )
