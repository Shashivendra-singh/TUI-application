import re
from typing import Optional

class ResponseGuard:
    """
    AUDIT T1/T2: Deterministic interceptor for common commands.
    Eliminates unnecessary LLM calls for static info.
    """
    
    # AUDIT T1: Regex list
    PATTERNS = [
        (r"(?i)what (can|do) you do", "I am CodeVigil, a senior-level AI code reviewer. I perform multi-phase audits, dependency mapping, and BRD verification."),
        (r"(?i)which agents", "I use five specialized agents: Architect, Developer, QA Engineer, DevExperience, and Product Manager."),
        (r"(?i)commands", "You can use: /scan, /triage, /verify, /report, and /costs. Type /help for details."),
        (r"(?i)hello|hi|hey", "Hello! I'm ready to audit your code. Use /help to see what I can do."),
    ]

    def intercept(self, message: str) -> Optional[str]:
        """Returns the guard response if matched, else None."""
        # AUDIT T1: loop and re.search
        for pattern, response in self.PATTERNS:
            if re.search(pattern, message):
                return response
        return None
