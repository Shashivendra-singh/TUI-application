"""
BaseAgent — Abstract base class for all CodeVigil review agents.

Every agent inherits from BaseAgent and overrides ``_build_system_prompt``
to supply its role-specific instructions.  The shared ``analyze()`` loop,
language detection, finding persistence, and Wave-1 context injection are
handled here so concrete agents stay focused on prompt engineering.
"""

from abc import ABC, abstractmethod
from typing import Optional, Any, TYPE_CHECKING, List

if TYPE_CHECKING:
    from pathlib import Path
    from codevigil.core.schemas import FindingList
    from codevigil.core.session import SessionManager

from langchain_core.prompts import ChatPromptTemplate
from rich.console import Console

from codevigil.providers.base import BaseProvider

console = Console()

PYTHON_EXTENSIONS = {".py", ".pyi"}
JS_EXTENSIONS = {".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs"}
CONFIG_FILENAMES = {
    ".env", ".env.local", ".env.production", ".env.staging",
    ".env.development", ".env.test",
}
CONFIG_SECRET_FILENAMES = {
    "secrets.json", "config.json", "app.config.json",
    "appsettings.json", "application.yaml", "application.yml",
}


class BaseAgent(ABC):
    """
    Abstract base for every CodeVigil review agent.

    Attributes:
        wave:       1 (independent) or 2 (receives Wave-1 context).
        role_name:  Human-readable role, e.g. "Software Architect".
        emoji:      Rich-console prefix, e.g. "🏗️".
        category:   Default ``category`` value stored in the findings table.
    """

    # Subclasses MUST override these four class attributes.
    wave: int = 0
    role_name: str = ""
    emoji: str = ""
    category: str = ""

    # Shared framework constants
    OUTPUT_SCHEMA = (
        'OUT: {"findings":[{"file_path":str,"line_start":int,"line_end":int,'
        '"severity":"CRITICAL|HIGH|MEDIUM|LOW",'
        '"title":str,"description":str,'
        '"remediation":str,"confidence":float}]}'
    )

    PM_OUTPUT_SCHEMA = (
        'OUT: {"findings":[{"file_path":str,"line_start":int,"line_end":int,'
        '"severity":"CRITICAL|HIGH|MEDIUM|LOW",'
        '"title":str,"description":str,'
        '"remediation":str,"confidence":float,'
        '"brd_status":"MET|PARTIAL|NOT_MET|N/A",'
        '"requirement_id":str}]}'
    )

    QUALITY_RULES = (
        "QUALITY: 1. Title names specific issue, not "
        "category. 2. Remediation is actionable with "
        "code example where possible."
    )

    def __init__(self, session: "SessionManager", provider: BaseProvider):
        self.session = session
        self.provider = provider

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def analyze(
        self,
        file_path: "Path",
        context: Optional["FindingList"] = None,
    ) -> "FindingList":
        """
        Review a single file and persist any findings.

        Args:
            file_path: Absolute path to the source file.
            context:   Wave-1 ``FindingList`` (only used by Wave-2 agents).

        Returns:
            The ``FindingList`` produced by the LLM (empty list on failure).
        """
        from codevigil.core.preprocessor import CodePreprocessor
        from codevigil.core.schemas import FindingList
        
        _preprocessor = CodePreprocessor()
        
        language = self._get_language(file_path)
        if language == "unknown":
            return FindingList(findings=[])

        # --- Pre-process: strip noise and check for trivial files ---
        pre = _preprocessor.preprocess(file_path, language)
        if pre.was_skipped:
            console.print(
                f"   ↳ {self.emoji} [{self.role_name}]  "
                f"{file_path.name:<25} "
                f"[dim]⏭  skipped ({pre.skip_reason})[/dim]"
            )
            return FindingList(findings=[])

        try:
            code_content = pre.cleaned_source
        except Exception as exc:
            console.print(
                f"   ↳ [yellow]{self.emoji} [{self.role_name}] "
                f"Skipping {file_path.name}: {exc}[/yellow]"
            )
            return FindingList(findings=[])

        prompt = self._build_prompt(language, code_content, context)

        try:
            # COST OPT: Use native structured output if provider supports it
            result: FindingList = self.provider.invoke_structured(
                prompt=prompt,
                output_schema=FindingList,
                file_path=str(file_path),
                code_content=code_content,
            )

            # --- PHASE B: Structured Output Normalization ---
            findings = self.parse_output(result)

            if findings:
                self._save_findings(str(file_path), findings)
                token_info = (
                    f"[dim](tokens: {pre.original_tokens:,} → {pre.cleaned_tokens:,}, "
                    f"-{pre.reduction_pct:.0f}%)[/dim]"
                    if pre.reduction_pct > 0 else ""
                )
                console.print(
                    f"   ↳ {self.emoji} [{self.role_name}]  "
                    f"{file_path.name:<25} → "
                    f"[red]{len(findings)}[/red] findings  {token_info}"
                )
            else:
                console.print(
                    f"   ↳ {self.emoji} [{self.role_name}]  "
                    f"{file_path.name:<25} → "
                    f"[green]clean[/green]"
                )

            return FindingList(findings=findings)

        except Exception as exc:
            console.print(
                f"   ↳ [bold red]{self.emoji} [{self.role_name}] "
                f"Failed on {file_path.name}: {exc}[/bold red]"
            )
            return FindingList(findings=[])

    def parse_output(self, raw_input: Any) -> list:
        """
        PHASE B: Structured Output normalization.
        Accepts str or dict/Model. Normalizes severity and confidence.
        """
        import json
        try:
            if isinstance(raw_input, str):
                data = json.loads(raw_input)
            elif hasattr(raw_input, "model_dump"):
                data = raw_input.model_dump()
            elif isinstance(raw_input, dict):
                data = raw_input
            else:
                data = {}

            # Handle Pydantic wrapper if present
            findings_raw = data.get("findings", data if isinstance(data, list) else [])
            if not isinstance(findings_raw, list):
                findings_raw = []

            final_findings = []
            for f in findings_raw:
                if not isinstance(f, dict): continue
                
                # Normalize severity
                sev = str(f.get("severity", "LOW")).upper()
                if sev not in ["CRITICAL", "HIGH", "MEDIUM", "LOW"]:
                    sev = "LOW"
                
                # Clamp confidence (handles both float and strings like 'HIGH')
                val = f.get("confidence", 1.0)
                if isinstance(val, str):
                    conf = {"HIGH": 0.9, "MEDIUM": 0.7, "LOW": 0.5}.get(val.upper(), 1.0)
                else:
                    conf = float(val)
                conf = max(0.0, min(1.0, conf))

                # Normalize remediation/suggestion
                rem = f.get("remediation", f.get("suggestion", "No remediation suggested."))

                # Create normalized finding
                from codevigil.core.schemas import Finding
                final_findings.append(Finding(
                    file_path=f.get("file_path", "unknown"),
                    line_start=int(f.get("line_start", 0)),
                    line_end=int(f.get("line_end", 0)),
                    severity=sev,
                    title=f.get("title", "Untitled Finding"),
                    description=f.get("description", "No description."),
                    remediation=rem,
                    confidence=conf
                ))
            return final_findings
        except Exception as e:
            # Audit requirement: logs warning, returns []
            import logging
            logging.warning(f"Failed to parse AI output: {e}")
            return []

    # ------------------------------------------------------------------
    # Prompt construction
    # ------------------------------------------------------------------

    def _build_prompt(
        self,
        language: str,  # Kept for compatibility, though modern prompts are multi-lingual
        file_content: str,
        context: Optional["FindingList"] = None,
    ) -> ChatPromptTemplate:
        """
        Assemble the full prompt for this agent.

        Wave-2 agents receive a ``WAVE 1 FINDINGS`` block before the file
        content so they can corroborate rather than duplicate.
        """
        system_prompt = self._build_system_prompt(language).replace("{", "{{").replace("}", "}}")
        messages = [("system", system_prompt)]

        # Context injection for Wave-2 agents
        if context and context.findings:
            findings_json = context.model_dump_json(indent=2)
            # Escape braces for ChatPromptTemplate
            findings_json_safe = findings_json.replace("{", "{{").replace("}", "}}")
            messages.append((
                "user",
                f"WAVE 1 FINDINGS (from Architect + Developer agents):\n"
                f"{findings_json_safe}\n\n"
                f"Your task: review the file below. Corroborate high-risk "
                f"Wave 1 findings with evidence from your perspective. "
                f"Do NOT duplicate findings already raised — add new insight "
                f"or confirm with additional evidence only.",
            ))

        messages.append((
            "user",
            "File Path: {file_path}\n\nCode Content:\n```\n{code_content}\n```",
        ))

        return ChatPromptTemplate.from_messages(messages)

    def _build_system_prompt(self, language: str = "unknown") -> str:
        """
        Assemble the final system-prompt string with schema, quality rules, and active skills.
        """
        from codevigil.core.skills_engine import get_skills_engine
        engine = get_skills_engine()
        skills_prompt = engine.get_skills_prompt(self.role_name)

        return (
            self.SYSTEM_PROMPT
            + "\n\n" + skills_prompt
            + "\n\n" + self.OUTPUT_SCHEMA
            + "\n\n" + self.QUALITY_RULES
        )

    # ------------------------------------------------------------------
    # Language detection
    # ------------------------------------------------------------------

    @staticmethod
    def _get_language(file_path: "Path") -> str:
        """Detect source language from file extension or name."""
        if file_path.suffix in PYTHON_EXTENSIONS:
            return "python"
        if file_path.suffix in JS_EXTENSIONS:
            return "javascript"
        if file_path.name in CONFIG_FILENAMES:
            return "config"
        if file_path.name in CONFIG_SECRET_FILENAMES:
            return "config"
        if file_path.suffix in {".ini", ".cfg", ".toml", ".yaml", ".yml"}:
            return "config"
        return "unknown"

    # ------------------------------------------------------------------
    # Persistence
    # ------------------------------------------------------------------

    def _save_findings(self, file_path: str, findings: list) -> None:
        """Insert findings into the session database."""
        with self.session.get_connection() as conn:
            for finding in findings:
                # Debug: track every finding attempt
                # console.print(f"   ↳ [dim][DEBUG] Persisting {finding.severity} finding: {finding.title}[/dim]")
                conn.execute(
                    """
                    INSERT OR IGNORE INTO findings
                    (session_id, file_path, line_start, line_end, 
                     severity, category, agent, title,
                     description, remediation, confidence, impact_scope)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        self.session.session_id,
                        file_path,
                        finding.line_start,
                        finding.line_end,
                        finding.severity,
                        self.category,
                        self.role_name,
                        finding.title,
                        finding.description,
                        finding.remediation,
                        finding.confidence,
                        "Local",
                    ),
                )
