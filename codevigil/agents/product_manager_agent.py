"""
ProductManagerAgent — Post-analysis: business alignment, summaries & BRD verification.

Two responsibilities:
1. ``summarize(file_path)`` — generates a module summary (purpose + key_functions)
   for the ``module_summaries`` table. Runs on ALL files (parallel), same as the
   old SummaryChain.
2. ``verify_brd(brd_path)`` — parses a BRD into atomic requirements, then verifies
   each against the FULL ``module_summaries`` table. Runs once, after all summaries
   exist. Replaces the old BRDVerifier.
"""

import json
from pathlib import Path
from typing import List, Optional, Any, TYPE_CHECKING

if TYPE_CHECKING:
    from codevigil.core.schemas import RequirementList, VerificationResult
    from codevigil.core.session import SessionManager

from langchain_core.prompts import ChatPromptTemplate
from rich.console import Console

from codevigil.agents.base_agent import BaseAgent
from codevigil.providers.base import BaseProvider

console = Console()


from codevigil.core.schemas import SummaryOutput

class ProductManagerAgent(BaseAgent):

    """
    Post-analysis agent — generates module summaries per-file and runs
    holistic BRD verification after all summaries exist.
    """

    wave = 1  # Summaries run alongside Wave 1
    role_name = "PM"
    emoji = "📋"
    category = "Business Alignment"

    SYSTEM_PROMPT = """ROLE: Requirement & Doc Auditor.
Verify file purpose and key responsibilities against common standards.
OUT: JSON {purpose: str, key_functions: [str|obj]}"""

    SUPPORTS_STRUCTURED_OUTPUT = True

    def __init__(self, session: "SessionManager", provider: BaseProvider, project_root: Path):
        super().__init__(session, provider)
        self.project_root = project_root

    def _build_system_prompt(self, language: str = "unknown") -> str:
        """Override to use PM_OUTPUT_SCHEMA."""
        return self.SYSTEM_PROMPT

    # ------------------------------------------------------------------
    # 1. Module Summarisation (per-file, parallel)
    # ------------------------------------------------------------------

    def summarize(self, file_path: Path) -> None:
        """Generate a module summary and persist to module_summaries table."""
        rel_path = "unknown"
        try:
            rel_path = str(file_path.relative_to(self.project_root))
            code_content = file_path.read_text(errors="ignore")
        except Exception as exc:
            console.print(
                f"   ↳ [yellow]{self.emoji} [{self.role_name}] "
                f"Skipping {rel_path}: {exc}[/yellow]"
            )
            return

        prompt = ChatPromptTemplate.from_messages([
            ("system",
             "Summarize file for BRD verification. "
             "Identify: frameworks/libs, concurrency/locking, tests, migrations. "
             "CRITICAL: You MUST include the 'purpose' field as a string. "
             "OUT: JSON {purpose: str, key_functions: [name: desc]}"),
            ("user", "File: {file_path}\n\nCode:\n```\n{code_content}\n```")
        ])

        try:
            result = self.provider.invoke_structured(
                prompt=prompt,
                output_schema=SummaryOutput,
                file_path=rel_path,
                code_content=code_content[:15000],
            )

            if result is None:
                console.print(
                    f"   ↳ [yellow]{self.emoji} [{self.role_name}] "
                    f"Summary skipped for {rel_path}: no usable output[/yellow]"
                )
                return

            # Harden access (handle both object and dict)
            if isinstance(result, dict):
                purpose = result.get("purpose", "")
                key_raw = result.get("key_functions", [])
            else:
                purpose = getattr(result, "purpose", "")
                key_raw = getattr(result, "key_functions", [])

            if not purpose:
                purpose = "Logic for this module."

            # Normalize key_functions to list[str]
            key_functions = []
            for item in key_raw:
                if isinstance(item, str):
                    key_functions.append(item)
                elif isinstance(item, dict):
                    # Combine name and desc
                    name = item.get("name", "func")
                    desc = item.get("desc") or item.get("description") or "logic"
                    key_functions.append(f"{name}: {desc}")
                else:
                    key_functions.append(str(item))

            with self.session.get_connection() as conn:
                conn.execute(
                    "UPDATE module_summaries SET purpose = ?, key_functions = ? "
                    "WHERE file_path = ?",
                    (purpose, json.dumps(key_functions), rel_path),
                )

            console.print(
                f"   ↳ {self.emoji} [{self.role_name}]  "
                f"{rel_path:<25} → [italic]summarised[/italic]"
            )

        except Exception as exc:
            console.print(
                f"   ↳ [bold red]{self.emoji} [{self.role_name}] "
                f"Summary failed on {rel_path}: {exc}[/bold red]"
            )



    # ------------------------------------------------------------------
    # 2. BRD Verification (holistic, after all summaries exist)
    # ------------------------------------------------------------------

    def verify_brd(self, brd_path: Path) -> None:
        """Parse a BRD and verify each requirement against module_summaries."""
        from codevigil.core.schemas import RequirementList
        
        console.print("\n🔍 [bold blue]Phase 4: BRD Verification[/bold blue]")

        try:
            brd_text = brd_path.read_text(encoding="utf-8")
        except Exception as exc:
            console.print(f"   ↳ [red]Error reading BRD file: {exc}[/red]")
            return

        console.print(f"   ↳ 📄 Parsing {brd_path.name} into atomic requirements...")

        # Parse BRD into atomic requirements
        parse_prompt = ChatPromptTemplate.from_messages([
            ("system", "Extract business, security, technical requirements. OUT: JSON {requirements: []}"),
            ("user", "Document Text:\n{text}")
        ])

        try:
            parsed: RequirementList = self.provider.invoke_structured(
                prompt=parse_prompt,
                output_schema=RequirementList,
                text=brd_text[:15000],
            )

            with self.session.get_connection() as conn:
                for req in parsed.requirements:
                    conn.execute(
                        "INSERT INTO brd_requirements (requirement, status, evidence) "
                        "VALUES (?, ?, ?)",
                        (f"[{req.category}] {req.description}", "PENDING", ""),
                    )

            console.print(
                f"   ↳ ✅ Extracted {len(parsed.requirements)} requirements."
            )

        except Exception as exc:
            console.print(f"   ↳ [red]BRD parsing failed: {exc}[/red]")
            return

        # Fetch all module summaries for holistic verification
        summaries = self._get_module_summaries()
        if not summaries:
            console.print(
                "   ↳ [yellow]No module summaries found. "
                "Did Phase 2 & 3 complete?[/yellow]"
            )
            return

        # Fetch pending requirements
        requirements = self._get_pending_requirements()
        if not requirements:
            console.print("   ↳ [green]No pending requirements to verify.[/green]")
            return

        console.print(
            f"   ↳ 📋 Verifying {len(requirements)} requirements against "
            f"{len(summaries)} module summaries..."
        )

        # Verify each requirement against the full summary context
        for req in requirements:
            self._verify_single_requirement(req, summaries)

        console.print("\n   ↳ ✅ [bold green]BRD Verification Complete.[/bold green]")

    # ------------------------------------------------------------------
    # BRD Helpers
    # ------------------------------------------------------------------

    def _verify_single_requirement(self, req: dict, summaries: list) -> None:
        from codevigil.core.schemas import VerificationResult
        
        prompt = ChatPromptTemplate.from_messages([
            ("system", "Audit requirement against summarizes. "
                       "OUT: JSON {status: MET|NOT_MET|UNSURE, justification: str, evidence_files: []}"),
            ("user",
             "Requirement ID: {req_id}\n"
             "Requirement: {req_desc}\n\n"
             "Codebase Module Summaries (JSON):\n{summaries}")
        ])

        short_desc = (
            req["requirement"][:60] + "..."
            if len(req["requirement"]) > 60
            else req["requirement"]
        )
        console.print(
            f"   ↳ ▶️  Verifying Req #{req['id']}: [italic]{short_desc}[/italic]"
        )

        try:
            result: VerificationResult = self.provider.invoke_structured(
                prompt=prompt,
                output_schema=VerificationResult,
                req_id=req["id"],
                req_desc=req["requirement"],
                summaries=json.dumps(summaries, indent=2),
            )

            self._save_verification_result(req["id"], result)

            if result.status == "MET":
                color = "green"
            elif result.status == "NOT_MET":
                color = "red"
            else:
                color = "yellow"

            console.print(
                f"      [{color} bold]{result.status}[/{color} bold] "
                f"| {result.justification}"
            )

        except Exception as exc:
            console.print(
                f"      [bold red]Error verifying requirement "
                f"#{req['id']}: {exc}[/bold red]"
            )

    def _get_module_summaries(self) -> list:
        with self.session.get_connection() as conn:
            rows = conn.execute("SELECT * FROM module_summaries").fetchall()

        summaries = []
        for row in rows:
            entry = dict(row)
            try:
                entry["key_functions"] = json.loads(entry["key_functions"] or "[]")
            except (json.JSONDecodeError, TypeError):
                entry["key_functions"] = []
            summaries.append(entry)
        return summaries

    def _get_pending_requirements(self) -> list:
        with self.session.get_connection() as conn:
            return [
                dict(row)
                for row in conn.execute(
                    "SELECT id, requirement FROM brd_requirements "
                    "WHERE status = 'PENDING'"
                ).fetchall()
            ]

    def _save_verification_result(self, req_id: int, result: "VerificationResult") -> None:
        with self.session.get_connection() as conn:
            conn.execute(
                "UPDATE brd_requirements SET status = ?, evidence = ? WHERE id = ?",
                (result.status, json.dumps(result.evidence_files), req_id),
            )
