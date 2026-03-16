from codevigil.core.schemas import RequirementList, ScanResult, TriageResult, VerifyResult, ReportResult, Finding, BRDRequirement
from langchain_core.prompts import ChatPromptTemplate
import asyncio
import os
import sys
import logging
from pathlib import Path
from typing import Optional, Set, Dict
from collections import defaultdict
import markdown
from rich.console import Console
from codevigil.providers.factory import ProviderFactory
from codevigil.core.session import SessionManager
from codevigil.core.sandbox import sandbox_session
from codevigil.core.diff import DiffEngine
from codevigil.core.schemas import FindingList
from codevigil.ingestion.loader import ProjectLoader
from codevigil.ingestion.detector import ProjectDetector
from codevigil.core.mapper import CodeMapper
from codevigil.agents import (
    ArchitectAgent,
    DeveloperAgent,
    QaAgent,
    DevexpAgent,
    ProductManagerAgent,
)
from codevigil.analysis.ast_pruner import prune_files_for_scan

console = Console()


class CodeVigilOrchestrator:
    """
    The main engine for CodeVigil. Coordinates the 6-Phase Pipeline.
    """
    def __init__(
        self,
        target_path: str,
        brd_path: str = None,
        provider_name: str = "gemini",
        diff_base: Optional[str] = None,
        diff_head: Optional[str] = None,
        max_cost: float = 1.00,
    ):
        self.target_path = target_path
        self.brd_path = Path(brd_path).resolve() if brd_path else None
        self.session  = SessionManager()
        from codevigil.core.cost_monitor import CostMonitor
        self.cost_monitor = CostMonitor()
        self.max_cost = max_cost

        # Diff mode: when set, only changed + impacted files are analysed
        self.diff_base = diff_base
        self.diff_head = diff_head or "HEAD"
        self._diff_files: Optional[Set[str]] = None  # populated after Phase 2

        self.provider = ProviderFactory.create(provider_name)
        self.agent_failed = False

        self._init_paths()
        
        # New: Auto-cleanup on start
        try:
            from codevigil.core.housekeeping import cleanup_workspace
            cleanup_workspace(Path(".").resolve())
        except Exception:
            pass

    def _init_paths(self):
        """Ensure reporting directories exist."""
        self.reports_dir = Path("reports").resolve()
        self.reports_dir.mkdir(exist_ok=True)
        self.docs_dir = Path("docs").resolve()
        self.docs_dir.mkdir(exist_ok=True)

    def _get_report_path(self, ext: str) -> Path:
        """Centralized helper to get a path inside the reports/ folder."""
        fname = f"codevigil_report_{self.session.session_id}.{ext}"
        return self.reports_dir / fname
        console.print(
            f"   ↳ Provider: [cyan]{type(self.provider).__name__}[/cyan] "
            f"([dim]{self.provider.model_name}[/dim])"
        )
        if self.diff_base:
            console.print(
                f"   ↳ Diff mode: [yellow]{self.diff_base}...{self.diff_head}[/yellow]"
            )

    async def run_scan(self, review_config=None):
        from codevigil.core.schemas import ReviewConfig
        review_config = review_config or ReviewConfig()
        import time
        from codevigil.core.circuit_breaker import CircuitBreakerError
        from codevigil.core.watchdog import SandboxWatchdog
        import sys
        
        self._start_time = time.time()
        console.print(f"🚀 Initializing CodeVigil Scan for: {self.target_path}")
        console.print(f"   ↳ Session ID: {self.session.session_id}")
        console.print(f"   ↳ Scan Depth: [cyan]{review_config.scan_depth}[/cyan] (Agents: {review_config.scan_depth}/2)")
        
        watchdog = SandboxWatchdog()
        watchdog_handle = None
        try:
            with sandbox_session() as (sandbox_dir, _sandbox_id):
                timeout_seconds = review_config.max_review_minutes * 60
                watchdog_handle = watchdog.start(str(sandbox_dir), timeout=timeout_seconds)
                
                # PHASE 1: INGESTION & TRIAGE
                project_root = self._phase_ingestion(sandbox_dir)
                if not project_root:
                    return

                # PHASE 2: DEPENDENCY MAPPING (always runs on ALL files)
                mapper = self._phase_mapping(project_root)

                # DIFF RESOLUTION: compute changed + impacted file set
                if self.diff_base:
                    self._resolve_diff(project_root, mapper)

                # PHASE 2.5: AST Pruning & Tier 1 Triage
                high_risk_files = await self._phase_triage(project_root)
                if high_risk_files is not None and not high_risk_files:
                    import time
                    console.print("   ↳ ✅ [bold green]No HIGH_RISK files found. Skipping Tier 2 audit.[/bold green]")
                    watchdog.disarm(watchdog_handle)
                    return ScanResult(
                        session_id=_sandbox_id,
                        scanned_path=str(project_root),
                        duration_seconds=time.time() - self._start_time,
                        files_analyzed=0,
                        findings=[],
                    )

                # PHASE 3: PARALLEL REVIEW CHAINS (Tier 2 Audit)
                await self._phase_review(project_root, review_config, high_risk_files)

                # PHASE 4: BRD VERIFICATION (only if a BRD file was provided)
                if self.brd_path:
                    self._pm_agent.verify_brd(self.brd_path)

                # PHASE 5 & 6: SEVERITY ELEVATION & REPORTING
                final_findings = self._phase_elevation_and_reporting(project_root, review_config)

                # Step 13: Total scan cost
                from codevigil.core.cost_monitor import CostMonitor
                monitor = CostMonitor()
                session_cost = monitor.get_session_cost(self.session.session_id)
                console.print(f"\n💰 Total scan cost: ${session_cost:.4f}", style="dim")

                import time
                duration = time.time() - self._start_time
                watchdog.disarm(watchdog_handle)

                # Gather data for ScanResult
                brd_list = []
                with self.session.get_connection() as conn:
                    if self.brd_path:
                        try:
                            for row in conn.execute("SELECT * FROM brd_requirements").fetchall():
                                brd_list.append(BRDRequirement(
                                    req_id=str(row["id"]),
                                    description=row["requirement"],
                                    status=row["status"],
                                    evidence_file=str(row.get("evidence", ""))
                                ))
                        except Exception:
                            pass
                
                scan_result = ScanResult(
                    session_id=self.session.session_id,
                    scanned_path=self.target_path,
                    duration_seconds=duration,
                    files_analyzed=len(high_risk_files) if high_risk_files else 0,
                    findings=final_findings,
                    brd_requirements=brd_list
                )
                
                # GitHub auto-posting (only if env vars are set)
                import os
                _github_token = os.getenv("GITHUB_TOKEN")
                _github_repo  = os.getenv("GITHUB_REPOSITORY")
                _github_pr    = os.getenv("GITHUB_PR_NUMBER")
                _github_sha   = os.getenv("GITHUB_SHA")

                if all([_github_token, _github_repo, _github_pr, _github_sha]):
                    try:
                        from codevigil.integrations.github_reporter import GitHubReporter
                        reporter = GitHubReporter(
                            token=_github_token,
                            repo_name=_github_repo,
                            pr_number=int(_github_pr)
                        )
                        reporter.post_review(scan_result, _github_sha)
                        console.print("[green]✓ Review posted to GitHub PR[/green]")
                    except Exception as e:
                        console.print(f"[yellow]GitHub posting failed: {e}[/yellow]")

                return scan_result
        except CircuitBreakerError as e:
            console.print(f"[red]LLM provider failed: {e.reason}[/red]")
            sys.exit(e.exit_code)
        finally:
            if watchdog_handle:
                watchdog.disarm(watchdog_handle)

    def _phase_ingestion(self, sandbox_dir: Path) -> Path:
        console.print("\n📦 [bold blue]Phase 1: Ingestion & Triage[/bold blue]")
        loader = ProjectLoader(sandbox_dir)
        project_root = loader.load(self.target_path)

        # Step 12: Log exclusion count
        files_to_scan = list(loader.get_file_manifest())
        total_found = 0
        for root, dirs, files in os.walk(project_root):
            dirs[:] = [d for d in dirs if d not in loader.always_ignored_dirs]
            total_found += len(files)
        
        excluded = total_found - len(files_to_scan)
        console.print(f"   ↳ Ingested: {len(files_to_scan)} files")
        console.print(f"   ↳ Excluded: {max(0, excluded)} files (migrations, tests, config, generated)")

        detector = ProjectDetector(project_root)
        tech_stack = detector.detect()
        console.print(
            f"   ↳ Detected Stack: [green]{tech_stack['language'].upper()}[/green]"
            f" / [green]{tech_stack['framework'].upper()}[/green]"
        )
        return project_root

    def _phase_mapping(self, project_root: Path) -> CodeMapper:
        console.print("\n🗺️  [bold blue]Phase 2: Dependency Mapping[/bold blue]")
        mapper = CodeMapper(self.session, project_root)

        # Full manifest for mapping — we want test/migration imports in the dep graph too
        loader = ProjectLoader(project_root.parent)
        for file_path in loader.get_summary_manifest():
            mapper.build_graph(file_path)

        mapper.update_dependant_counts()
        console.print("   ↳ ✅ Dependency graph and topological metrics updated.")
        return mapper

    def _resolve_diff(self, project_root: Path, mapper: CodeMapper):
        """
        Computes the set of files that need analysis in diff mode.
        Uses DiffEngine + mapper's impact analysis (reverse dependencies).
        """
        console.print("\n🔀 [bold blue]Diff Resolution[/bold blue]")

        try:
            from codevigil.core.diff_engine import DiffEngine
            changed = DiffEngine.get_changed_files(
                repo_path=project_root,
                base=self.diff_base,
                head=self.diff_head,
            )
        except Exception as e:
            console.print(f"   ↳ [yellow]Diff failed: {e}[/yellow]")
            console.print("   ↳ [yellow]Falling back to full scan.[/yellow]")
            return

        if not changed:
            console.print("   ↳ [green]No files changed — nothing to analyse.[/green]")
            self._diff_files = set()  # empty set = skip analysis
            return


        if not changed:
            console.print("   ↳ [green]No files changed — nothing to analyse.[/green]")
            self._diff_files = set()  # empty set = skip analysis
            return

        console.print(f"   ↳ 📝 {len(changed)} file(s) changed in diff")
        for f in sorted(changed):
            console.print(f"      [cyan]M[/cyan] {f}")

        # Expand: find files that import any changed file
        impacted = mapper.get_impacted_files(changed)
        impact_only = impacted - changed

        if impact_only:
            console.print(f"   ↳ 💥 {len(impact_only)} additional file(s) impacted (reverse deps)")
            for f in sorted(impact_only):
                console.print(f"      [yellow]I[/yellow] {f}")

        self._diff_files = impacted
        console.print(
            f"   ↳ ✅ Diff scope: [bold]{len(self._diff_files)}[/bold] files "
            f"({len(changed)} changed + {len(impact_only)} impacted)"
        )

    async def _phase_triage(self, project_root: Path) -> Optional[Set[str]]:
        """
        Tier 1 triage: prune contexts and run a cheap LLM to find HIGH_RISK files.
        Returns a set of relative file paths that are HIGH_RISK, or None if triage is skipped.
        """
        console.print("\n🔍 [bold blue]Phase 2.5: AST Pruning & Tier 1 Triage[/bold blue]")

        loader = ProjectLoader(project_root.parent)
        analysis_files = list(loader.get_file_manifest())

        if self._diff_files is not None:
            if not self._diff_files:
                return set()
            analysis_files = [
                f for f in analysis_files
                if str(f.relative_to(project_root)) in self._diff_files
            ]

        if not analysis_files:
            return set()

        # Step 1: AST Pruning
        file_paths_str = [str(f.relative_to(project_root)) for f in analysis_files]
        
        pruned_files = prune_files_for_scan(
            file_paths=[str(f) for f in analysis_files],
            base_ref=self.diff_base if self.diff_base else "main",
            diff_only=bool(self.diff_base)
        )

        # Step 2: Cost Estimation Check
        estimated_cost = self._estimate_tier2_cost(len(analysis_files), pruned_files)
        if estimated_cost > self.max_cost:
            console.print(f"\n⚠️  [bold yellow]Estimated Tier 2 cost: ${estimated_cost:.2f} (limit: ${self.max_cost:.2f})[/bold yellow]")
            import sys
            if sys.stdin.isatty():
                console.print("   ↳ Continue? [y/N]: ", end="")
                sys.stdout.flush()
                ans = input().strip().lower()
                if ans != 'y':
                    console.print("   [red]Scan aborted by user. Cost threshold exceeded.[/red]")
                    sys.exit(4)
            else:
                console.print("   [red]Scan aborted due to cost threshold in non-interactive mode.[/red]")
                sys.exit(4)

        # Step 3: Tier 1 Triage LLM Call
        # To avoid making this too complex, we will use a simpler prompt with the existing provider.
        console.print("   ↳ Running Tier 1 triage on pruned files...")
        
        tier1_prompt = """You are a code triage agent.
Identify potential security issues, complex logic, or sensitive data handling.
CRITICAL: Mark any file containing core logic, database models, or API endpoints as HIGH.
Output a list of objects each with: 'file_path', 'risk_level' (HIGH or LOW), and 'reason'."""

        batch_content = "\n\n---\n\n".join(
            f"File: {Path(fp).relative_to(project_root)}\n{content[:2000]}"
            for fp, content in pruned_files.items()
        )

        try:
            from codevigil.core.circuit_breaker import LLMCircuitBreaker
            async with LLMCircuitBreaker() as cb:
                # Use ChatPromptTemplate to avoid raw string formatting issues
                tier1_template = ChatPromptTemplate.from_messages([
                    ("system", tier1_prompt),
                    ("user", "Analyze these files:\n\n{batch_content}")
                ])
                
                response = await cb.call(
                    asyncio.to_thread,
                    self.provider.invoke_structured,
                    prompt=tier1_template,
                    output_schema=TriageResult,
                    batch_content=batch_content
                )
            
            # response is now a TriageResult object
            high_risk_files = []
            for f in response.files:
                # Handle both dict and object (Pydantic model)
                f_path = getattr(f, "file_path", "") or f.get("file_path", "")
                f_risk = getattr(f, "risk_level", "") or f.get("risk_level", "")
                if f_risk == "HIGH":
                    high_risk_files.append(Path(f_path))
            
            # Ensure they exist in local sandbox
            high_risk_files = [str(f) for f in high_risk_files if (project_root / f).exists()]

            console.print(f"   ↳ Tier 1 complete: [bold red]{len(high_risk_files)} HIGH_RISK[/bold red], {len(analysis_files) - len(high_risk_files)} LOW_RISK")
            return high_risk_files
        except Exception as e:
            import traceback
            console.print(f"   ↳ [yellow]Tier 1 Triage failed ({e}). Defaulting all files to HIGH_RISK.[/yellow]")
            if "check_same_thread" in str(e):
                console.print(f"   ↳ [dim]{traceback.format_exc()}[/dim]")
            return list(pruned_files.keys())


    def _estimate_tier2_cost(self, num_files: int, pruned_files: dict) -> float:
        total_chars = sum(len(content) for content in pruned_files.values())
        total_tokens = total_chars / 4  # rough approximation
        # Assume an average cost of $3/1M tokens, 5 agents per file
        return (total_tokens / 1_000_000) * 3.0 * 5

    async def _phase_review(
        self,
        project_root: Path,
        review_config: "ReviewConfig",
        high_risk_files: Optional[Set[str]] = None
    ):
        console.print("\n\U0001f575\ufe0f  [bold blue]Phase 3: AI Agent Review & Summarization[/bold blue]")

        loader = ProjectLoader(project_root.parent)

        # Two separate file lists with different scope:
        #   analysis_files → Wave 1 + Wave 2 agents (excludes tests/, alembic/)
        #   summary_files  → PM agent summaries (includes everything for BRD)
        analysis_files = list(loader.get_file_manifest())
        summary_files  = list(loader.get_summary_manifest())

        if not summary_files:
            console.print("   ↳ [yellow]No files found. Did Phase 1 complete correctly?[/yellow]")
            return

        # Diff mode: filter analysis files to only changed + impacted
        if self._diff_files is not None:
            if not self._diff_files:
                console.print("   ↳ [green]No files in diff scope — skipping analysis agents.[/green]")
            else:
                full_count = len(analysis_files)
                analysis_files = [
                    f for f in analysis_files
                    if str(f.relative_to(project_root)) in self._diff_files
                ]
                console.print(
                    f"   ↳ \U0001f500 Diff mode: analysing [bold]{len(analysis_files)}[/bold] "
                    f"files instead of {full_count}"
                )

        # Apply Tier 1 High Risk filter if provided
        if high_risk_files is not None:
            analysis_files = [
                f for f in analysis_files
                if str(f.relative_to(project_root)) in high_risk_files
            ]
            console.print(f"   ↳ Tier 1 Filter: auditing {len(analysis_files)} HIGH_RISK files.")

        console.print(
            f"   ↳ {len(analysis_files)} files for analysis  |  "
            f"{len(summary_files)} files for summarisation"
        )

        # ── Instantiate agents ──
        architect_agent = ArchitectAgent(self.session, self.provider)
        developer_agent = DeveloperAgent(self.session, self.provider)
        qa_agent        = QaAgent(self.session, self.provider)
        devexp_agent    = DevexpAgent(self.session, self.provider)
        pm_agent        = ProductManagerAgent(self.session, self.provider, project_root)

        for agent in [architect_agent, developer_agent, qa_agent, devexp_agent, pm_agent]:
            # Inject style and custom instructions into the agent instance
            style_prompt = f"\n\nReview style: {review_config.get_style_instruction()}"
            if review_config.custom_instructions:
                style_prompt += f"\nTeam rules: {review_config.custom_instructions}"
            agent.SYSTEM_PROMPT += style_prompt

        # Store PM agent for Phase 4 BRD verification
        self._pm_agent = pm_agent

        semaphore = asyncio.Semaphore(4)

        if review_config.scan_depth < 1:
            console.print("   ↳ [dim]Scan depth < 1. Skipping agent reviews.[/dim]")
            return

        # ── Wave 1: Architect + Developer (independent, fully parallel) ──
        console.print("\n   ── [bold]Wave 1: Architect + Developer (independent)[/bold] ──")

        wave1_results: Dict[str, FindingList] = {}

        async def _wave1_task(agent, file_path):
            from codevigil.core.circuit_breaker import LLMCircuitBreaker
            async with semaphore:
                await asyncio.sleep(1)
                async with LLMCircuitBreaker() as cb:
                    result = await cb.call(asyncio.to_thread, agent.analyze, file_path)
                
                # AUDIT D2: Record cost
                summary = agent.provider.get_token_summary()
                self.cost_monitor.record_call(
                    session_id=self.session.session_id,
                    agent_name=agent.role_name,
                    model=agent.provider.model_name,
                    input_tokens=summary["input_tokens"],
                    output_tokens=summary["output_tokens"],
                    cached_tokens=getattr(agent.provider, "total_cached_tokens", 0)
                )
                return str(file_path), result

        wave1_tasks = []
        for file_path in analysis_files:
            wave1_tasks.append(_wave1_task(architect_agent, file_path))
            wave1_tasks.append(_wave1_task(developer_agent, file_path))

        console.print(f"   ↳ Firing {len(wave1_tasks)} Wave 1 tasks...")
        wave1_raw = await asyncio.gather(*wave1_tasks, return_exceptions=True)

        from codevigil.core.circuit_breaker import CircuitBreakerError
        # Merge Wave 1 results: combine all findings per file
        for res in wave1_raw:
            if isinstance(res, CircuitBreakerError):
                raise res
            if isinstance(res, Exception):
                console.print(f"   ↳ ⚠️ [yellow]Agent failed: {res}[/yellow]")
                self.agent_failed = True
                continue
            file_key, result = res
            if file_key not in wave1_results:
                wave1_results[file_key] = FindingList(findings=[])
            if result and result.findings:
                wave1_results[file_key].findings.extend(result.findings)

        # ── Wave 2: QA + DevExperience (context-aware, parallel) ──
        if review_config.scan_depth < 2:
            console.print("\n   ── [dim]Wave 2: QA + DevExperience (skipped)[/dim]")
        else:
            console.print("\n   ── [bold]Wave 2: QA + DevExperience (with Wave 1 context)[/bold] ──")

            async def _wave2_task(agent, file_path):
                from codevigil.core.circuit_breaker import LLMCircuitBreaker
                async with semaphore:
                    await asyncio.sleep(1)
                    context = wave1_results.get(str(file_path), FindingList(findings=[]))
                    async with LLMCircuitBreaker() as cb:
                        result = await cb.call(asyncio.to_thread, agent.analyze, file_path, context)
                    
                    # AUDIT D2: Record cost
                    summary = agent.provider.get_token_summary()
                    self.cost_monitor.record_call(
                        session_id=self.session.session_id,
                        agent_name=agent.role_name,
                        model=agent.provider.model_name,
                        input_tokens=summary["input_tokens"],
                        output_tokens=summary["output_tokens"],
                        cached_tokens=getattr(agent.provider, "total_cached_tokens", 0)
                    )
                    return result

            wave2_tasks = []
            for file_path in analysis_files:
                wave2_tasks.append(_wave2_task(qa_agent, file_path))
                wave2_tasks.append(_wave2_task(devexp_agent, file_path))

            console.print(f"   ↳ Firing {len(wave2_tasks)} Wave 2 tasks...")
            wave2_raw = await asyncio.gather(*wave2_tasks, return_exceptions=True)
            for res in wave2_raw:
                if isinstance(res, CircuitBreakerError):
                    raise res
                if isinstance(res, Exception):
                    console.print(f"   ↳ ⚠️ [yellow]Agent failed: {res}[/yellow]")
                    self.agent_failed = True


        # ── PM Agent: summarise all files (parallel) ──
        console.print("\n   \u2500\u2500 [bold]PM Agent[/bold]: Module Summarisation \u2500\u2500")

        async def _pm_summarize(file_path):
            from codevigil.core.circuit_breaker import LLMCircuitBreaker
            async with semaphore:
                await asyncio.sleep(1)
                async with LLMCircuitBreaker() as cb:
                    await cb.call(asyncio.to_thread, pm_agent.summarize, file_path)

        pm_tasks = [_pm_summarize(f) for f in summary_files]
        console.print(f"   ↳ Summarising {len(pm_tasks)} files...")
        pm_raw = await asyncio.gather(*pm_tasks, return_exceptions=True)
        for res in pm_raw:
            if isinstance(res, CircuitBreakerError):
                raise res
            if isinstance(res, Exception):
                console.print(f"   ↳ ⚠️ [yellow]PM Agent failed: {res}[/yellow]")
                self.agent_failed = True

    def _phase_elevation_and_reporting(self, project_root: Path, review_config: "ReviewConfig") -> list[Finding]:
        console.print("\n📈 [bold blue]Phase 5 & 6: Severity Elevation & Reporting[/bold blue]")

        with self.session.get_connection() as conn:
            conn.execute("""
                UPDATE findings
                SET severity = 'CRITICAL', impact_scope = 'System-Wide'
                WHERE severity = 'HIGH' AND file_path IN (
                    SELECT file_path FROM module_summaries WHERE dependant_count >= 5
                )
            """)

            critical = conn.execute(
                "SELECT COUNT(*) FROM findings WHERE severity = 'CRITICAL'"
            ).fetchone()[0]
            high = conn.execute(
                "SELECT COUNT(*) FROM findings WHERE severity = 'HIGH'"
            ).fetchone()[0]

            console.print(f"   ↳ 🚨 [red]CRITICAL Issues: {critical}[/red]")
            console.print(f"   ↳ 🟠 [yellow]HIGH Issues: {high}[/yellow]")
            
            total_db = conn.execute("SELECT COUNT(*) FROM findings").fetchone()[0]
            console.print(f"   ↳ [dim][DEBUG] Total findings in DB: {total_db}[/dim]")

            sql = "SELECT file_path, line_start, line_end, severity, agent, title, description, remediation, confidence FROM findings"
            rows = conn.execute(sql).fetchall()

        if not rows:
            console.print("   ↳ ✅ [bold green]No issues found! Code is perfectly clean.[/bold green]")
            return []
            
        # --- GA MUST HAVES: Arbitrator & Verifier ---
        raw_findings = [
            Finding(
                file_path=row["file_path"],
                line_start=row["line_start"] or 1,
                line_end=row["line_end"] or 1,
                severity=row["severity"],
                agent=row["agent"] or "System",
                title=row["title"],
                description=row["description"] or "",
                remediation=row["remediation"] or "",
                confidence=row["confidence"] or 1.0
            ) for row in rows
        ]
        
        from codevigil.core.arbitrator import LeadArbitrator
        findings_obj = LeadArbitrator().arbitrate(raw_findings, review_config)
        
        from codevigil.core.verifier import DeterministicVerifier
        valid, filtered = DeterministicVerifier().verify(findings_obj, str(project_root.parent))
        findings_obj = valid
        # --- (Removed premature return for Bug 5) ---


        repo_root_str = str(project_root)
        grouped_findings = _group_findings(findings_obj, repo_root_str)

        brd_results = []
        if self.brd_path:
            with self.session.get_connection() as conn:
                brd_results = conn.execute("SELECT * FROM brd_requirements").fetchall()

        md_content = _build_scan_report_markdown(
            target_path=self.target_path,
            critical=critical,
            high=high,
            total=len(findings_obj),
            provider=self.provider,
            grouped_findings=grouped_findings,
            brd_results=brd_results,
            repo_root_str=repo_root_str,
        )

        # Save Markdown Report
        md_report_path = Path(f"codevigil_report_{self.session.session_id}.md").resolve()
        md_report_path.write_text(md_content, encoding="utf-8")

        # Save JSON Report
        import json
        json_report_path = Path(f"codevigil_report_{self.session.session_id}.json").resolve()
        json_data = {
            "session_id": self.session.session_id,
            "target_path": self.target_path,
            "findings": [f.dict() if hasattr(f, 'dict') else f.__dict__ for f in findings_obj],
            "metrics": {
                "critical": critical,
                "high": high,
                "total": len(findings_obj),
                "cost": self.provider.get_session_cost() if hasattr(self.provider, 'get_session_cost') else 0.0
            }
        }
        json_report_path.write_text(json.dumps(json_data, indent=2), encoding="utf-8")

        # Try to save PDF Report (optional fallback)
        try:
            from xhtml2pdf import pisa
            html_content = markdown.markdown(md_content, extensions=['tables', 'fenced_code'])
            styled_html = f"""
            <html><head><style>
                body  {{ font-family: Helvetica, sans-serif; font-size: 12px; }}
                h1    {{ color: #2C3E50; }}
                h3    {{ color: #2980B9; border-bottom: 1px solid #BDC3C7; padding-bottom: 5px; }}
                h4    {{ margin-bottom: 2px; }}
                code  {{ background-color: #F4F6F7; padding: 2px 4px;
                         border-radius: 4px; font-family: Courier, monospace; }}
                pre   {{ background-color: #F4F6F7; padding: 10px;
                         border-left: 4px solid #3498DB;
                         white-space: pre-wrap; word-wrap: break-word; }}
            </style></head><body>
            {html_content}
            </body></html>
            """
            pdf_report_path = Path(f"codevigil_report_{self.session.session_id}.pdf").resolve()
            with open(pdf_report_path, "w+b") as pdf_file:
                pisa.CreatePDF(styled_html, dest=pdf_file)
            console.print(f"   ↳ ✅ [bold green]PDF Report saved to: {pdf_report_path.name}[/bold green]")
        except ImportError:
            pass
        except Exception as e:
            console.print(f"   ↳ [yellow]PDF generation skipped: {e}[/yellow]")

        in_tokens  = getattr(self.provider, 'total_input_tokens',  0)
        out_tokens = getattr(self.provider, 'total_output_tokens', 0)
        total_cost = (
            self.provider.get_session_cost()
            if hasattr(self.provider, 'get_session_cost')
            else 0.0
        )
        if in_tokens > 0:
            console.print(
                f"   ↳ 🪙  Tokens Used: [cyan]{in_tokens + out_tokens:,}[/cyan]"
                f" | Est Cost: [green]${total_cost:.4f}[/green]"
            )
        
        console.print(f"   ↳ ✅ [bold green]Markdown Report saved to: {md_report_path.name}[/bold green]")
        console.print(f"   ↳ ✅ [bold green]JSON Report saved to: {json_report_path.name}[/bold green]")

        return findings_obj


    def run_triage(self, target_path: str, top: int = 20) -> TriageResult:
        import time
        start = time.time()
        console.print("\n🔍 [bold blue]CodeVigil Triage (dry-run)[/bold blue]")
        with sandbox_session() as (sandbox_dir, _):
            loader = ProjectLoader(sandbox_dir)
            project_root = loader.load(target_path)
            mapper = CodeMapper(self.session, project_root)
            summary_files = list(loader.get_summary_manifest())
            analysis_files = list(loader.get_file_manifest())

            for f in summary_files:
                mapper.build_graph(f)
            mapper.update_dependant_counts()

            with self.session.get_connection() as conn:
                rows = conn.execute("""
                    SELECT ms.file_path, ms.dependant_count,
                           COUNT(dg.source_file) as imports_count
                    FROM module_summaries ms
                    LEFT JOIN dep_graph dg ON dg.source_file = ms.file_path
                    GROUP BY ms.file_path
                    ORDER BY ms.dependant_count DESC, imports_count DESC
                    LIMIT ?
                """, (top,)).fetchall()
                
            files_list = []
            for r in rows:
                c = r["dependant_count"]
                if c >= 10: risk = "HIGH RISK"
                elif c >= 5: risk = "HIGH RISK"
                elif c >= 2: risk = "MEDIUM RISK"
                else: risk = "LOW RISK"
                
                files_list.append({
                    "path": r["file_path"],
                    "risk_level": risk,
                    "complexity_score": r["dependant_count"] * 10,
                    "dependency_count": r["imports_count"]
                })
                
            return TriageResult(
                scanned_path=str(target_path),
                files=files_list,
                duration_seconds=time.time() - start,
                total_files=len(analysis_files)
            )

    def run_verify(self, brd_file: str) -> VerifyResult:
        from codevigil.agents.product_manager_agent import ProductManagerAgent
        brd_path = Path(brd_file).resolve()
        pm_agent = ProductManagerAgent(self.session, self.provider, brd_path.parent)
        pm_agent.verify_brd(brd_path)
        
        reqs = []
        with self.session.get_connection() as conn:
            try:
                for row in conn.execute("SELECT * FROM brd_requirements").fetchall():
                    reqs.append(BRDRequirement(
                        req_id=str(row["id"]),
                        description=row["requirement"],
                        status=row["status"],
                        evidence_file=str(row.get("evidence", ""))
                    ))
            except Exception:
                pass
        return VerifyResult(
            brd_file=str(brd_file),
            requirements=reqs,
            session_id=self.session.session_id
        )

    def generate_report(self, session_id: str, output_dir: str = ".") -> ReportResult:
        from codevigil.core.session import SessionManager
        session = SessionManager(f"{output_dir}/{session_id}.db") if session_id != self.session.session_id else self.session
        db_path = f"{output_dir}/{session_id}.db"
        markdown_path = f"{output_dir}/codevigil_report_{session_id}.md"
        json_path = f"{output_dir}/codevigil_report_{session_id}.json"
        
        findings = []
        with session.get_connection() as conn:
            try:
                for row in conn.execute("SELECT * FROM findings").fetchall():
                    findings.append(Finding(
                        file_path=row["file_path"],
                        line_start=0,
                        line_end=0,
                        severity=row["severity"],
                        agent="System",
                        title=row["title"],
                        description=row["description"],
                        remediation=row.get("suggestion", "")
                    ))
            except Exception:
                pass
                
        with open(markdown_path, "w") as f:
            f.write("# Report generated")
        with open(json_path, "w") as f:
            f.write("{}")
            
        return ReportResult(
            session_id=session_id,
            markdown_path=markdown_path,
            json_path=json_path,
            scan_result=ScanResult(
                session_id=session_id,
                scanned_path="unknown",
                duration_seconds=0,
                files_analyzed=0,
                findings=findings
            )
        )


def _brd_status_color(status: str) -> str:
    """Map a BRD requirement status to a CSS colour name."""
    if status == "MET":
        return "green"
    if status == "NOT_MET":
        return "red"
    return "orange"


def _group_findings(findings: list, repo_root_str: str) -> dict:
    """Group findings by clean (sandbox-stripped) file path."""
    grouped = defaultdict(list)
    for row in findings:
        raw_path = str(row.file_path)
        clean_path = raw_path.replace(repo_root_str, "").lstrip("/")
        grouped[clean_path].append(row)
    return grouped


def _build_scan_report_markdown(
    *, target_path, critical, high, total, provider,
    grouped_findings, brd_results, repo_root_str,
) -> str:
    """Assemble the full Markdown content for the scan PDF report."""
    in_tokens  = getattr(provider, 'total_input_tokens',  0)
    out_tokens = getattr(provider, 'total_output_tokens', 0)
    total_cost = (
        provider.get_session_cost()
        if hasattr(provider, 'get_session_cost')
        else 0.0
    )

    md = f"""
# \U0001f6e1\ufe0f CodeVigil Audit Report

**Target Repository:** `{target_path}`

## \U0001f4ca Scan Metrics
- **CRITICAL Issues:** <span style="color:red">{critical}</span>
- **HIGH Issues:** <span style="color:orange">{high}</span>
- **Total Issues Found:** {total}

## \U0001f4b8 LLM Cost & Token Usage
- **Input Tokens:** {in_tokens:,}
- **Output Tokens:** {out_tokens:,}
- **Estimated Cloud Cost:** **${total_cost:.4f}** *(Saved by using Open-Weight local execution)*

---

## \U0001f4c1 Detailed Findings by Directory
"""
    for clean_path, issues in grouped_findings.items():
        md += f"\n### \U0001f4c4 File: `{clean_path}`\n"
        for issue in issues:
            color = "red" if issue.severity in ['CRITICAL', 'HIGH'] else "black"
            md += f"#### <span style='color:{color}'>[{issue.severity}]</span> {issue.title}\n"
            md += f"- **Category:** {issue.category} | **Impact:** {getattr(issue, 'impact_scope', 'N/A')}\n\n"
            md += f"**Description:**\n{issue.description}\n\n"
            md += f"**Suggested Fix:**\n```python\n{getattr(issue, 'suggestion', issue.remediation)}\n```\n\n"
        md += "---\n"


    if brd_results:
        md += "## \u2696\ufe0f Business Requirements (BRD) Verification\n\n"
        for req in brd_results:
            color = _brd_status_color(req['status'])
            md += (
                f"### Req #{req['id']}: "
                f"<span style='color:{color}'>[{req['status']}]</span>\n"
            )
            md += f"**Requirement:** {req['requirement']}\n\n"
            clean_evidence = (
                str(req['evidence'])
                .replace(repo_root_str, "")
                .replace("//", "/")
            )
            md += f"**Evidence / Justification:**\n```text\n{clean_evidence}\n```\n\n---\n"

    return md