════════════════════════════════════════════════════════════
SECTION 1: PROJECT IDENTITY
════════════════════════════════════════════════════════════

1.1 What the project does (3-5 sentences, technical)
CodeVigil is an AI-powered static analysis and code review engine deployed as a CLI and TUI tool. It utilizes multiple LLM agents (Architect, Reviewer, Security) to run deep architectural and security scans against local codebases. Scans are executed inside ephemeral tmpfs-mounted sandboxes with an AST-pruning preprocessor for token optimization. It outputs actionable insights via terminal tables, rich chat interfaces, and automated GitHub PR inline comments.

1.2 The intended user and their workflow
Lead Application Security Engineers, Staff Engineers, and DevOps teams. They use CodeVigil in their local terminal (via the TUI) to interactively inspect repositories and triage legacy codebase blast radii, or integrate it into CI/CD pipelines via the webhook server to automatically review and comment on GitHub Pull Requests.

1.3 Current version / maturity level
v1.0 GA (Production Ready)

1.4 Stack: language, framework, key libraries with versions


════════════════════════════════════════════════════════════
SECTION 2: COMPLETE FILE TREE
════════════════════════════════════════════════════════════

codevigil/__init__.py
codevigil/agents/__init__.py
codevigil/agents/architect_agent.py
codevigil/agents/base_agent.py
codevigil/agents/developer_agent.py
codevigil/agents/devexperience_agent.py
codevigil/agents/product_manager_agent.py
codevigil/agents/qa_agent.py
codevigil/analysis/__init__.py
codevigil/analysis/ast_indexer.py
codevigil/analysis/ast_pruner.py
codevigil/analysis/cache.py
codevigil/analysis/context_builder.py
codevigil/brd/__init__.py
codevigil/brd/parser.py
codevigil/cli.py
codevigil/core/__init__.py
codevigil/core/arbitrator.py
codevigil/core/circuit_breaker.py
codevigil/core/diff.py
codevigil/core/mapper.py
codevigil/core/meta.py
codevigil/core/orchestrator.py
codevigil/core/preprocessor.py
codevigil/core/sandbox.py
codevigil/core/schemas.py
codevigil/core/session.py
codevigil/core/verifier.py
codevigil/core/watchdog.py
codevigil/core/watchdog_process.py
codevigil/ingestion/__init__.py
codevigil/ingestion/detector.py
codevigil/ingestion/loader.py
codevigil/integrations/__init__.py
codevigil/integrations/github_reporter.py
codevigil/plugins/__init__.py
codevigil/plugins/pr_reviewer/__init__.py
codevigil/plugins/pr_reviewer/cache/ai_result_cache.py
codevigil/plugins/pr_reviewer/cache/diff_cache.py
codevigil/plugins/pr_reviewer/config/prompts/__init__.py
codevigil/plugins/pr_reviewer/config/quality_gate.py
codevigil/plugins/pr_reviewer/config/rulesets/__init__.py
codevigil/plugins/pr_reviewer/context/code_index.py
codevigil/plugins/pr_reviewer/context/retrieval.py
codevigil/plugins/pr_reviewer/context/symbol_search.py
codevigil/plugins/pr_reviewer/diff/change_graph.py
codevigil/plugins/pr_reviewer/diff/chunker.py
codevigil/plugins/pr_reviewer/diff/impact_analyzer.py
codevigil/plugins/pr_reviewer/diff/parser.py
codevigil/plugins/pr_reviewer/diff/semantic_diff.py
codevigil/plugins/pr_reviewer/diff/test_impact.py
codevigil/plugins/pr_reviewer/engines/ai_request.py
codevigil/plugins/pr_reviewer/engines/ai_validation.py
codevigil/plugins/pr_reviewer/engines/ast_analyzers/__init__.py
codevigil/plugins/pr_reviewer/engines/base.py
codevigil/plugins/pr_reviewer/engines/dependency_scanner.py
codevigil/plugins/pr_reviewer/engines/diagram_engine.py
codevigil/plugins/pr_reviewer/engines/hybrid_engine.py
codevigil/plugins/pr_reviewer/engines/patch_validator.py
codevigil/plugins/pr_reviewer/engines/risk_engine.py
codevigil/plugins/pr_reviewer/engines/rule_engine.py
codevigil/plugins/pr_reviewer/engines/sensitive_data.py
codevigil/plugins/pr_reviewer/filters/file_filter.py
codevigil/plugins/pr_reviewer/filters/limits.py
codevigil/plugins/pr_reviewer/github_client.py
codevigil/plugins/pr_reviewer/learning/module_risk_db.py
codevigil/plugins/pr_reviewer/orchestrator.py
codevigil/plugins/pr_reviewer/pipeline/review_pipeline.py
codevigil/plugins/pr_reviewer/review/commenter.py
codevigil/plugins/pr_reviewer/review/deduplicator.py
codevigil/plugins/pr_reviewer/review/formatter.py
codevigil/plugins/pr_reviewer/review/summary.py
codevigil/providers/__init__.py
codevigil/providers/anthropic_provider.py
codevigil/providers/base.py
codevigil/providers/factory.py
codevigil/providers/google_provider.py
codevigil/providers/huggingface_provider.py
codevigil/providers/ollama_provider.py
codevigil/providers/openai_provider.py
codevigil/reporting/__init__.py
codevigil/server/__init__.py
codevigil/server/webhook_server.py
codevigil/tui/__init__.py
codevigil/tui/app.py
codevigil/tui/chat_worker.py
codevigil/tui/config.py
codevigil/tui/intent_router.py
codevigil/tui/local_chat.py
codevigil/tui/overlays.py
codevigil/tui/preprocessor.py
codevigil/tui/screens/__init__.py
codevigil/tui/screens/chat_screen.py
codevigil/tui/screens/findings.py
codevigil/tui/screens/onboard.py
codevigil/tui/screens/scan.py
codevigil/tui/screens/setup.py
codevigil/tui/screens/test_uilogger.py
codevigil/tui/tui_output_renderer.py
codevigil/tui/widgets/__init__.py
codevigil/tui/widgets/findings_card.py
codevigil/tui/widgets/model_selector.py
codevigil/tui/widgets/progress_panel.py
codevigil/tui/widgets/response_guard.py
main.py
scripts/smoke_test.py
scripts/verify_gap_closure.py
scripts/verify_pr_features.py
scripts/verify_setup.py
scripts/verify_tui_renderer.py
test_a_mod.py
test_b_mod.py
test_console_patch.py
test_intercept.py
test_layout.py
test_textual.py
tests/test_agents.py
tests/test_commenter.py
tests/test_diff.py
tests/test_loader.py
tests/test_preprocessor.py
tests/test_sandbox.py

Config files (*.toml, *.yaml, *.json at root level):
pyproject.toml
Taskfile.yaml (if present)
.gitignore

Non-python files that matter:
codevigil/tui/chat.tcss
README.md

════════════════════════════════════════════════════════════
SECTION 3: ARCHITECTURE MAP
════════════════════════════════════════════════════════════

codevigil/core/: Core pipeline. Owns the orchestration (CodeVigilOrchestrator), logic layers for sandboxing, AST manipulation, database session mapping, arbitration, and hallucination verification. Does NOT own UI/frontend elements.

codevigil/agents/: The LLM agent personas. Owns the specific prompts and parsing logic for the Reviewer, Security, QA, and Architect agents. Does NOT own LLM completion API execution.

codevigil/providers/: The AI model connector layer. Operates the Factory, Base wrappers, and specific implements (OpenAI, Anthropic, Ollama, HuggingFace). Owns HTTP/Library calling for AI.

codevigil/tui/: The UI. Owns all Textual components, CSS, screens, config loading, and TUI routing. Does NOT own scan execution logic, but triggers it in background threads.

codevigil/server/: Webhook backend. Owns the FastAPI application handling GitHub trigger requests.

codevigil/integrations/: Side-effect integrations. Owns the GitHubReporter for dropping PR comments.

codevigil/cli.py: The Typer entrypoint. Owns the parsing of CLI flags and subcommands (scan, report, triage, serve).

Dependency Graph:
  cli.py
    ├── core/orchestrator.py
    │     ├── core/sandbox.py
    │     ├── core/session.py
    │     ├── analysis/ast_pruner.py
    │     ├── agents/
    │     │     ├── architect_agent.py
    │     │     ├── developer_agent.py
    │     │     └── ...
    │     ├── core/arbitrator.py
    │     ├── core/verifier.py
    │     └── integrations/github_reporter.py
    ├── server/webhook_server.py
    └── tui/app.py
          ├── tui/screens/chat_screen.py
          ├── tui/screens/setup.py
          ├── tui/config.py
          └── providers/factory.py

════════════════════════════════════════════════════════════
SECTION 4: EVERY CLASS AND FUNCTION — FULL SIGNATURES
════════════════════════════════════════════════════════════

File: codevigil/__init__.py
  (Only imports or no classes/functions)

File: codevigil/cli.py
  Module-level functions:
    def main(ctx: typer.Context) -> None:
    def tui():
    def launch_tui():
    def scan( target_path: str = typer.Argument(..., help="Local directory path or GitHub URL to scan"), brd: Optional[str] = typer.Option( None, "--brd", "-b", help="Path to a Markdown BRD file for Phase 4 verification" ), provider: str = typer.Option( "gemini", "--provider", "-p", help="LLM provider alias to use. Run `codevigil providers` to see all options." ), diff: bool = typer.Option( False, "--diff", "-d", help="Enable diff-only mode: analyse only changed + impacted files" ), base: str = typer.Option( "main", "--base", help="Git ref to diff against (branch, tag, or commit). Only used with --diff." ), head: str = typer.Option( "HEAD", "--head", help="Git ref for current state. Only used with --diff." ), agents: Optional[str] = typer.Option( None, "--agents", help="Comma-separated agent list (e.g. architect,developer)" ), fmt: Optional[str] = typer.Option( None, "--format", type=click.Choice(["pdf","html"]), help="Output format" ), max_cost: float = typer.Option( 1.00, "--max-cost", help="Max spend per scan in USD" ), style:        str  = typer.Option("balanced", help="strict|balanced|lenient"), focus:        list[str] = typer.Option([], help="Focus areas (repeatable)"), instructions: str  = typer.Option("", help="Custom review instructions"), max_time:     int  = typer.Option(10, help="Max review time in minutes"), github_pr:    int  = typer.Option(None, help="Post results to GitHub PR number"), github_repo:  str  = typer.Option(None, help="GitHub repo 'owner/repo'"), ):
    def verify( brd: str = typer.Argument(..., help="Path to the .md BRD file"), provider: str = typer.Option( "gemini", "--provider", "-p", help="LLM provider to use for parsing and verification" ), session_db: Optional[str] = typer.Option( None, "--session", "-s", help="Path to an existing session SQLite database to verify against. " "If omitted, starts a fresh in-memory session." ), ):
    def providers():
    def triage( target_path: str = typer.Argument(..., help="Local directory path or GitHub URL"), top: int = typer.Option( 20, "--top", "-n", help="Number of highest-priority files to display" ), json_output: bool = typer.Option( False, "--json", help="Output raw JSON instead of a table (useful for scripting)" ), ):
    def report( session_db: str = typer.Argument(..., help="Path to an existing session SQLite database"), output: str = typer.Option( "codevigil_report.pdf", "--output", "-o", help="Output path for the regenerated PDF report" ), ):
    def _risk_label(count: int) -> str:
    def _status_color(status: str) -> str:
    def _build_report_markdown( grouped: dict, critical: int, high: int, total: int, brd_results: list ) -> str:
    def serve( host: str = "0.0.0.0", port: int = 8000, workers: int = 2 ):

File: codevigil/reporting/__init__.py
  (Only imports or no classes/functions)

File: codevigil/ingestion/__init__.py
  (Only imports or no classes/functions)

File: codevigil/ingestion/detector.py
  Classes:
    class ProjectDetector:
      def __init__(self, project_root: Path):
      def detect(self) -> Dict[str, str]:
      def _detect_python_framework(self) -> str:
      def _detect_node_framework(self) -> str:
      def _has_signature(self, keywords: list) -> bool:
      def _check_file(self, path: Path, keywords: list) -> bool:

File: codevigil/ingestion/loader.py
  Classes:
    class ProjectLoader:
      def __init__(self, sandbox_dir: Path):
      def load(self, source: str, token: str = None) -> Path:
      def _clone_github(self, url: str, token: str = None) -> Path:
      def _copy_local(self, path: str) -> Path:
      def _load_gitignore(self) -> None:
      def _is_gitignored(self, file_path: Path) -> bool:
      def get_file_manifest(self) -> Generator[Path, None, None]:
      def get_summary_manifest(self) -> Generator[Path, None, None]:
      def _walk(self, ignored_dirs: set) -> Generator[Path, None, None]:

File: codevigil/core/__init__.py
  (Only imports or no classes/functions)

File: codevigil/core/arbitrator.py
  Classes:
    class LeadArbitrator:
      def arbitrate(self, findings: list[Finding], review_config: ReviewConfig = None) -> list[Finding]:
  Module-level functions:
    def get_cosine_similarity(str1: str, str2: str) -> float:

File: codevigil/core/circuit_breaker.py
  Classes:
    class CircuitBreakerError(Exception):
      def __init__(self, exit_code: int, reason: str):
    class LLMCircuitBreaker:
      def __init__(self):
      async def __aenter__(self):
      async def __aexit__(self, exc_type, exc_val, exc_tb):
      async def call(self, coro_func, *args, **kwargs):
  Module-level functions:
    def with_circuit_breaker(func):

File: codevigil/core/diff.py
  Classes:
    class DiffEngine:
      def get_changed_files( repo_path: Path, base: str = "main", head: str = "HEAD", ) -> Set[str]:

File: codevigil/core/mapper.py
  Classes:
    class CodeMapper:
      def __init__(self, session: SessionManager, project_root: Path):
      def build_graph(self, file_path: Path):
      def _parse_python(self, file_path: Path):
      def _handle_import_from(self, file_path: Path, node: ast.ImportFrom):
      def _resolve_relative_import( self, source_file: Path, module: str, level: int ) -> str:
      def _parse_js_ts(self, file_path: Path):
      def _record_import(self, source: Path, target: str):
      def update_dependant_counts(self):
      def get_impacted_files(self, changed_files: Set[str]) -> Set[str]:
  Key constants / module-level variables:
    PYTHON_EXTENSIONS
    JS_EXTENSIONS

File: codevigil/core/meta.py
  Classes:
    class ProviderMeta(type):
      def __new__(mcs, name, bases, namespace):

File: codevigil/core/orchestrator.py
  Classes:
    class CodeVigilOrchestrator:
      def __init__( self, target_path: str, brd_path: str = None, provider_name: str = "gemini", diff_base: Optional[str] = None, diff_head: Optional[str] = None, max_cost: float = 1.00, ):
      async def run_scan(self, review_config=None):
      def _phase_ingestion(self, sandbox_dir: Path) -> Path:
      def _phase_mapping(self, project_root: Path) -> CodeMapper:
      def _resolve_diff(self, project_root: Path, mapper: CodeMapper):
      async def _phase_triage(self, project_root: Path) -> Optional[Set[str]]:
      def _estimate_tier2_cost(self, num_files: int, pruned_files: dict) -> float:
      async def _phase_review(self, project_root: Path, high_risk_files: Optional[Set[str]] = None):
      def _phase_elevation_and_reporting(self, project_root: Path):
      def run_triage(self, target_path: str, top: int = 20) -> TriageResult:
      def run_verify(self, brd_file: str) -> VerifyResult:
      def generate_report(self, session_id: str, output_dir: str = ".") -> ReportResult:
  Module-level functions:
    def _brd_status_color(status: str) -> str:
    def _group_findings(findings: list, repo_root_str: str) -> dict:
    def _build_scan_report_markdown( *, target_path, critical, high, total, provider, grouped_findings, brd_results, repo_root_str, ) -> str:

File: codevigil/core/preprocessor.py
  Classes:
    class PreprocessResult:
    class CodePreprocessor:
      def preprocess(self, file_path: Path, language: str) -> PreprocessResult:
      def _strip_python(self, source: str) -> str:
      def _strip_javascript(self, source: str) -> str:
      def _strip_python_docstrings(self, source: str) -> str:
      def _strip_triple_quoted_strings(self, source: str) -> str:
      def _strip_js_block_comments(self, source: str) -> str:
      def _remove_standalone_comments(self, source: str, comment_char: str) -> str:
      def _collapse_blank_lines(self, source: str) -> str:
      def _trivial_skip_reason(self, file_path: Path, cleaned_source: str) -> Optional[str]:
  Module-level functions:
    def estimate_tokens(text: str) -> int:

File: codevigil/core/sandbox.py
  Module-level functions:
    def sandbox_session():
    def run_scan_subprocess(repo_url: str, llm_provider: str, api_key: str, sandbox_dir: Path):

File: codevigil/core/schemas.py
  Classes:
    class ModuleSummary(BaseModel):
    class Finding(BaseModel):
    class FindingList(BaseModel):
    class Requirement(BaseModel):
    class RequirementList(BaseModel):
    class VerificationResult(BaseModel):
    class Finding:
    class BRDRequirement:
    class ScanResult:
    class TriageResult:
    class VerifyResult:
    class ReportResult:
    class ReviewConfig:
      def get_style_instruction(self) -> str:
      def get_min_severity_for_style(self) -> list[str]:
      def matches_focus(self, category: str) -> bool:

File: codevigil/core/session.py
  Classes:
    class SessionManager:
      def __init__(self, db_path=":memory:"):
      def get_connection(self):
      def _init_schema(self):

File: codevigil/core/verifier.py
  Classes:
    class DeterministicVerifier:
      def verify(self, findings: list[Finding], sandbox_path: str) -> tuple[list[Finding], list[Finding]]:
      def _mark_filtered(self, finding: Finding, reason: str, filtered_list: list):

File: codevigil/core/watchdog.py
  Classes:
    class SandboxWatchdog:
      def start(self, sandbox_path: str, timeout: int = 600) -> subprocess.Popen:
      def disarm(self, handle: subprocess.Popen):

File: codevigil/core/watchdog_process.py
  Module-level functions:
    def is_process_alive(pid: int) -> bool:
    def main():

File: codevigil/analysis/__init__.py
  (Only imports or no classes/functions)

File: codevigil/analysis/ast_indexer.py
  Classes:
    class ASTIndexer:
      def __init__(self, repo_path: str):
      def build(self) -> dict:
      def build_diff(self) -> dict:
      def load(self) -> dict:
      def get_functions(self, file_path: str) -> list[dict]:
      def search_function(self, func_name: str) -> list[dict]:
      def get_stats(self) -> dict:
      def _iter_python_files(self):
      def _parse_file(self, file_path: Path) -> list[dict]:
      def _extract_calls(self, func_node: ast.AST) -> list[str]:
      def _git_changed_files(self) -> list[str]:
      def _save(self) -> None:
      def _load(self) -> None:
  Key constants / module-level variables:
    INDEX_DIR
    INDEX_FILE
    SKIP_DIRS

File: codevigil/analysis/ast_pruner.py
  Module-level functions:
    def _build_parsers() -> dict:
    def get_changed_lines(file_path: str, base_ref: str = "main") -> list[int]:
    def extract_relevant_blocks( file_path: str, changed_lines: list[int], include_context_lines: int = 5 ) -> str:
    def _find_containing_blocks(node, changed_lines: set, source: str) -> list[str]:
    def _line_range_extraction( source: str, changed_lines: list[int], context: int = 5 ) -> str:
    def prune_files_for_scan( file_paths: list[str], base_ref: str = "main", diff_only: bool = True ) -> dict[str, str]:
  Key constants / module-level variables:
    PARSERS

File: codevigil/analysis/cache.py
  Classes:
    class ResultCache:
      def __init__(self, repo_path: str):
      def _cache_file(self) -> Path:
      def _load(self) -> None:
      def _save(self) -> None:
      def _hash(code: str) -> str:
      def get(self, code: str) -> Optional[str]:
      def set(self, code: str, result: str) -> None:
      def clear(self) -> None:
      def stats(self) -> dict:
  Key constants / module-level variables:
    CACHE_DIR
    MAX_CACHE_AGE_SECONDS
    MAX_CACHE_ENTRIES

File: codevigil/analysis/context_builder.py
  Classes:
    class ContextBuilder:
      def __init__(self, repo_path: str):
      def ensure_index(self) -> None:
      def build_scan_context(self, target_path: str) -> str:
      def build_function_context(self, file_path: str, func_name: str) -> str:
      def build_review_context(self, query: str) -> str:
      def _build_file_context(self, file_path: Path) -> str:
      def _build_dir_context(self, dir_path: Path) -> str:
      def _format_function( self, file_path: str, func: dict, source_lines: list[str], ) -> str:
  Key constants / module-level variables:
    MAX_FUNCTIONS_PER_FILE
    MAX_LINES_PER_FUNCTION
    MAX_FILES_PER_SCAN

File: codevigil/tui/__init__.py
  (Only imports or no classes/functions)

File: codevigil/tui/app.py
  Classes:
    class CodeVigilApp(App):
      def on_mount(self) -> None:
      def show_findings(self, findings: list) -> None:
  Module-level functions:
    def launch() -> None:

File: codevigil/tui/chat_worker.py
  Module-level functions:
    def main():

File: codevigil/tui/config.py
  Classes:
    class TUIConfig:
      def __init__(self):
      def github_token(self) -> str:
      def github_token(self, value: str) -> None:
      def selected_provider(self) -> str:
      def selected_provider(self, value: str) -> None:
      def get_api_key(self, provider: str) -> str:
      def set_api_key(self, provider: str, key: str) -> None:
      def has_api_key(self, provider: str) -> bool:
      def last_scan_path(self) -> str:
      def last_scan_path(self, value: str) -> None:
      def env_var_for(self, provider: str) -> str:
  Module-level functions:
    def _load_raw() -> dict:
    def _save_raw(data: dict) -> None:
  Key constants / module-level variables:
    CONFIG_DIR
    CONFIG_FILE

File: codevigil/tui/intent_router.py
  Module-level functions:
    def extract_command(model_output: str) -> Optional[str]:
    def resolve_path(text: str) -> str:
    def keyword_fallback(user_input: str) -> Optional[str]:
    def process_output(model_output: str, user_input: str) -> dict:
  Key constants / module-level variables:
    COMMAND_PATTERN

File: codevigil/tui/local_chat.py
  Classes:
    class LocalChatEngine:
      def __init__(self):
      def get_instance(cls):
      def is_model_present(self) -> bool:
      def ensure_model(self) -> Path:
      def load_model(self):
      def clear_history(self):
      def route(self, prompt: str) -> str:
      def handle_message(self, user_input: str) -> dict:
      def _log_fallback(self, user_input: str, resolved_command: str):
      def generate_stream(self, prompt: str) -> Iterator[str]:
  Key constants / module-level variables:
    MODEL_REPO
    MODEL_FILE
    MODEL_DIR

File: codevigil/tui/overlays.py
  Classes:
    class ModelPickerOverlay(ModalScreen[object]):
      def __init__(self, **kwargs):
      def compose(self) -> ComposeResult:
      def on_button_pressed(self, event: Button.Pressed) -> None:
      def on_input_submitted(self, event: Input.Submitted) -> None:
    class TaskPickerOverlay(ModalScreen[object]):
      def __init__(self, **kwargs):
      def compose(self) -> ComposeResult:
      def on_button_pressed(self, event: Button.Pressed) -> None:
    class ReviewConfigOverlay(ModalScreen[object]):
      def compose(self) -> ComposeResult:
      def on_button_pressed(self, event: Button.Pressed) -> None:
  Key constants / module-level variables:
    _TASK_MODES

File: codevigil/tui/preprocessor.py
  Module-level functions:
    def detect_command(text: str) -> Optional[str]:
    def detect_security_signals(code: str) -> list[dict]:
    def format_signals_for_llm(signals: list[dict]) -> str:
    def extract_functions(file_path: str) -> list[dict]:
    def build_code_context(file_path: str, func_name: Optional[str] = None) -> str:
  Key constants / module-level variables:
    VULN_PATTERNS

File: codevigil/tui/tui_output_renderer.py
  Module-level functions:
    def format_scan_result(result: ScanResult) -> Group:
    def format_triage_result(result: TriageResult) -> Group:
    def format_verify_result(result: VerifyResult) -> Group:
    def format_report_result(result: ReportResult) -> Group:
    def render_to_chat(renderable, console: Console = None) -> str:

File: codevigil/tui/screens/__init__.py
  (Only imports or no classes/functions)

File: codevigil/tui/screens/chat_screen.py
  Classes:
    class BotBubble(Widget):
      def __init__(self, timestamp: str = ""):
      def compose(self) -> ComposeResult:
      def log(self) -> RichLog:
      def write(self, text) -> None:
      def clear_and_set(self, text: str) -> None:
    class UserBubble(Widget):
      def __init__(self, text: str):
      def compose(self) -> ComposeResult:
    class ThinkingBubble(Widget):
      def compose(self) -> ComposeResult:
      def show(self) -> None:
      def hide(self) -> None:
    class ReportCard(Container):
      def __init__(self, findings: list, scan_path: str, report_path: Optional[Path] = None):
      def compose(self) -> ComposeResult:
      def on_button_pressed(self, event: Button.Pressed) -> None:
      def _export(self, fmt: str) -> None:
    class ProposedActionBubble(Container):
      def __init__(self, command: str):
      def compose(self) -> ComposeResult:
    class ChatScreen(Screen):
      def __init__(self):
      def compose(self) -> ComposeResult:
      def on_mount(self) -> None:
      def on_input_submitted(self, event: Input.Submitted) -> None:
      def on_button_pressed(self, event: Button.Pressed) -> None:
      def update_status_bar(self, text: str):
      def on_model_picker_overlay_dismiss(self, result):
      def on_task_picker_overlay_dismiss(self, result):
      def on_review_config_overlay_dismiss(self, result):
      def action_new_chat(self) -> None:
      def action_open_setup(self) -> None:
      def action_cancel_or_quit(self) -> None:
      def _handle_message(self, text: str) -> None:
      def _start_local_chat(self, text: str) -> None:
      def _poll_chat_output(self) -> None:
      def _propose_command(self, cmd: str) -> None:
      def _execute_proposed_command(self) -> None:
      def _cancel_proposed_command(self, remove_ui: bool = True) -> None:
      def _run_local_chat_thread(self, prompt: str) -> None:
      def _start_scan(self, scan_path: str, mode: str) -> None:
      def _run_scan(self, scan_path: str, provider: str, bubble: BotBubble, mode: str = "full_scan") -> None:
      def _start_triage(self, path: str) -> None:
      def _run_triage(self, path: str, bubble: BotBubble) -> None:
      def _start_verify(self, brd_file: str) -> None:
      def _run_verify(self, brd_file: str, bubble: BotBubble) -> None:
      def _start_report(self, session_id: str) -> None:
      def _run_report(self, session: str, bubble: BotBubble) -> None:
      def _cancel_scan(self) -> None:
      def _add_user_msg(self, text: str) -> None:
      def _add_bot_msg(self, text: str) -> None:
      def _add_system_msg(self, text: str) -> None:
      def _new_bot_bubble(self) -> BotBubble:
      def _mount_report_card(self, findings: list, scan_path: str) -> None:
      def _scroll_bottom(self) -> None:
      def _set_typing(self, active: bool, show_thinking: bool = True) -> None:
      def _update_tokens(self) -> None:
      def _detect_git_branch(self) -> None:
      def _model_label(model_id: str) -> str:
  Key constants / module-level variables:
    _SEV_STYLE

File: codevigil/tui/screens/findings.py
  Classes:
    class FindingsBrowserScreen(Screen):
      def __init__(self, findings: list):
      def compose(self) -> ComposeResult:
      def on_mount(self) -> None:
      def _populate_table(self, findings: list) -> None:
      def on_data_table_row_selected(self, event: DataTable.RowSelected) -> None:
      def _get_filtered(self) -> list:
      def _apply_filter(self, sev: str) -> None:
      def action_filter_critical(self) -> None:
      def action_filter_high(self) -> None:
      def action_filter_all(self) -> None:
      def action_export_pdf(self) -> None:
      def on_button_pressed(self, event: Button.Pressed) -> None:
      def _do_export(self) -> None:
  Module-level functions:
    def _sev_markup(sev: str) -> str:
  Key constants / module-level variables:
    _SEV_ORDER
    _SEV_STYLES

File: codevigil/tui/screens/onboard.py
  Classes:
    class OnboardScreen(Screen):
      def __init__(self):
      def compose(self) -> ComposeResult:
      def on_button_pressed(self, event: Button.Pressed) -> None:
      def _select_provider(self, provider: str) -> None:
      def _save_and_continue(self) -> None:
      def action_skip(self) -> None:
  Key constants / module-level variables:
    _WELCOME

File: codevigil/tui/screens/scan.py
  Classes:
    class ScanScreen(Screen):
      def __init__(self, scan_path: str, provider: str):
      def compose(self) -> ComposeResult:
      def on_mount(self) -> None:
      def _start_scan(self) -> None:
      def _run_scan(self) -> None:
      def _log(self, text: str) -> None:
      def _set_status(self, text: str) -> None:
      def _set_progress(self, value: int) -> None:
      def _handle_result(self, result) -> None:
      def on_button_pressed(self, event: Button.Pressed) -> None:
      def _export_pdf(self) -> None:
  Key constants / module-level variables:
    _SEV_STYLE

File: codevigil/tui/screens/setup.py
  Classes:
    class ProviderSetupScreen(Screen):
      def __init__(self):
      def compose(self) -> ComposeResult:
      def on_button_pressed(self, event: Button.Pressed) -> None:
      def _select_provider(self, provider: str) -> None:
      def _save_key(self) -> None:
      def _save_github_key(self) -> None:

File: codevigil/tui/screens/test_uilogger.py
  Classes:
    class UILogger:
      def __init__(self):
      def print(self, *args, **kwargs):

File: codevigil/tui/widgets/__init__.py
  (Only imports or no classes/functions)

File: codevigil/tui/widgets/findings_card.py
  Classes:
    class FindingCard(Widget):
      def __init__(self, finding, expanded: bool = False):
      def compose(self) -> ComposeResult:
      def on_click(self) -> None:
      def watch_expanded(self, value: bool) -> None:
  Key constants / module-level variables:
    _SEV_STYLES

File: codevigil/tui/widgets/model_selector.py
  Classes:
    class ModelSelectorWidget(Widget):
      def __init__(self):
      def compose(self) -> ComposeResult:
      def watch_selected(self, value: str) -> None:
      def on_button_pressed(self, event: Button.Pressed) -> None:

File: codevigil/tui/widgets/progress_panel.py
  Classes:
    class ScanProgressPanel(Widget):
      def __init__(self):
      def compose(self) -> ComposeResult:
      def watch_phase(self, value: str) -> None:
      def watch_progress(self, value: int) -> None:
      def update_progress(self, phase: str, pct: int, log: str = "") -> None:
      def reset(self) -> None:

File: codevigil/tui/widgets/response_guard.py
  Classes:
    class GuardedResponse:
  Module-level functions:
    def intercept(user_message: str) -> Optional[GuardedResponse]:
  Key constants / module-level variables:
    _CAPABILITIES_RESPONSE
    _COMMANDS_RESPONSE
    _AGENTS_RESPONSE
    _HOW_IT_WORKS_RESPONSE
    _GREETING_RESPONSE
    _PROVIDERS_RESPONSE
    _DIFF_RESPONSE
    _BRD_RESPONSE

File: codevigil/plugins/__init__.py
  Module-level functions:
    def load_plugins():

File: codevigil/plugins/pr_reviewer/__init__.py
  (Only imports or no classes/functions)

File: codevigil/plugins/pr_reviewer/github_client.py
  Classes:
    class GitHubClient:
      def __init__(self, token: str, base_url: Optional[str] = None):
      def get_repo(self, repo_name: str) -> Repository:
      def get_pr(self, repo_name: str, pr_number: int) -> PullRequest:
      def get_pr_diff(self, repo_name: str, pr_number: int) -> str:
      def get_pr_metadata(self, repo_name: str, pr_number: int) -> Dict[str, Any]:
      def get_changed_files(self, repo_name: str, pr_number: int) -> List[str]:
      def post_review_comment( self, repo_name: str, pr_number: int, file_path: str, line: int, body: str, commit_sha: Optional[str] = None, ) -> None:
      def post_pr_comment(self, repo_name: str, pr_number: int, body: str) -> None:
      def submit_review( self, repo_name: str, pr_number: int, body: str, event: str = "COMMENT", comments: Optional[List[Dict]] = None, ) -> None:
      def create_check_run( self, repo_name: str, head_sha: str, name: str = "CodeVigil PR Review", status: str = "in_progress", conclusion: Optional[str] = None, title: str = "", summary: str = "", annotations: Optional[List[Dict]] = None, ) -> int:
      def update_check_run( self, repo_name: str, check_run_id: int, status: str = "completed", conclusion: str = "neutral", title: str = "", summary: str = "", annotations: Optional[List[Dict]] = None, ) -> None:

File: codevigil/plugins/pr_reviewer/orchestrator.py
  Classes:
    class ReviewConfig:
      def __post_init__(self):
    class PROrchestrator:
      def __init__(self, config: ReviewConfig):
      def run(self) -> PipelineResult:
      def run_local_diff(self, raw_diff: str) -> PipelineResult:
      def _print_cli_results(self, result: PipelineResult, context: PRContext) -> None:
      def _post_to_github(self, result: PipelineResult, context: PRContext) -> None:

File: codevigil/plugins/pr_reviewer/filters/file_filter.py
  Classes:
    class ScanTier(str, Enum):
    class FileFilter:
      def classify(self, file_path: str) -> ScanTier:
      def filter(self, chunks: List[FileChunk]) -> List[FileChunk]:
      def partition(self, chunks: List[FileChunk]) -> tuple[List[FileChunk], List[FileChunk]]:

File: codevigil/plugins/pr_reviewer/filters/limits.py
  Classes:
    class ReviewMode(str, Enum):
    class PRStats:
      def from_chunks(cls, chunks: List[FileChunk]) -> "PRStats":
    class PRLimitsGuard:
      def determine_mode( self, stats: PRStats, requested_mode: ReviewMode = ReviewMode.DEEP, ) -> ReviewMode:
      def should_skip_ai(self, stats: PRStats) -> bool:
      def get_ai_chunk_budget(self, stats: PRStats, mode: ReviewMode) -> int:
  Key constants / module-level variables:
    _MAX_FILES_DEEP
    _MAX_FILES_BALANCED
    _MAX_FILES_ABSOLUTE
    _MAX_LINES_DEEP
    _MAX_LINES_BALANCED
    _MAX_LINES_ABSOLUTE
    _MAX_AI_CHUNKS

File: codevigil/plugins/pr_reviewer/pipeline/review_pipeline.py
  Classes:
    class PipelineResult:
    class ReviewPipeline:
      def __init__( self, ai_client: Optional[AIRequestClient] = None, enable_ai: bool = True, review_mode: ReviewMode = ReviewMode.DEEP, repo_root: str = ".", ):
      def execute(self, raw_diff: str, context: PRContext) -> PipelineResult:
      def _print_token_summary(self, usage: dict) -> None:

File: codevigil/plugins/pr_reviewer/context/code_index.py
  Classes:
    class CodeIndex:
      def build(self):
      def get_symbol_context(self, symbol_name: str):

File: codevigil/plugins/pr_reviewer/context/retrieval.py
  Classes:
    class ContextRetrieval:
      def __init__(self, repo_root: str = "."):
      def build_context(self, chunks: List[FileChunk], base_context: PRContext) -> PRContext:
      def _find_definition(self, symbol_name: str, max_lines: int = 30) -> Optional[str]:
      def _find_callers(self, func_name: str, exclude_files: Set[str] = None) -> List[str]:
      def _find_related_tests(self, source_path: str) -> List[str]:
      def _read_file(self, path: str) -> Optional[str]:
      def _should_skip_dir(self, dirpath: str) -> bool:
      def _get_file_tree(self, max_depth: int = 3) -> List[str]:

File: codevigil/plugins/pr_reviewer/context/symbol_search.py
  Classes:
    class SymbolSearch:
      def find_callers(self, function_name: str):

File: codevigil/plugins/pr_reviewer/cache/ai_result_cache.py
  Classes:
    class AIResultCache:
      def __init__(self, cache_dir: str = ".codevigil_cache", ttl: int = DEFAULT_TTL_SECONDS):
      def _load(self) -> None:
      def _save(self) -> None:
      def compute_key(code_content: str, prompt_version: str = "v1", context_hash: str = "") -> str:
      def get(self, key: str) -> Optional[List[Dict]]:
      def store(self, key: str, findings: List[Dict], tokens_used: int = 0) -> None:
      def get_stats(self) -> Dict[str, Any]:
      def prune_expired(self) -> int:
  Key constants / module-level variables:
    DEFAULT_TTL_SECONDS

File: codevigil/plugins/pr_reviewer/cache/diff_cache.py
  Classes:
    class DiffCache:
      def __init__(self, cache_dir: str = ".codevigil_cache", ttl: int = DEFAULT_TTL_SECONDS):
      def _load(self) -> None:
      def _save(self) -> None:
      def _hash_content(content: str) -> str:
      def is_cached(self, diff_content: str) -> bool:
      def get(self, diff_content: str) -> Optional[List[Dict]]:
      def store(self, diff_content: str, findings: List[Dict]) -> None:
      def invalidate(self, diff_content: str) -> None:
      def invalidate_repo(self, repo_name: str) -> int:
      def prune_expired(self) -> int:
      def size(self) -> int:
  Key constants / module-level variables:
    DEFAULT_TTL_SECONDS

File: codevigil/plugins/pr_reviewer/config/quality_gate.py
  Classes:
    class QualityGateConfig:
      def should_block(self, findings: list) -> tuple[bool, str]:
      def conclusion(self, findings: list) -> str:

File: codevigil/plugins/pr_reviewer/config/prompts/__init__.py
  (Only imports or no classes/functions)

File: codevigil/plugins/pr_reviewer/config/rulesets/__init__.py
  (Only imports or no classes/functions)

File: codevigil/plugins/pr_reviewer/learning/module_risk_db.py
  Classes:
    class ModuleRiskDB:
      def __init__(self, db_path: str = ".codevigil_cache/module_risk.json"):
      def _load(self) -> None:
      def _save(self) -> None:
      def track_issues(self, file_path: str, issue_count: int, pr_number: int = 0) -> None:
      def get_bug_weight(self, file_path: str) -> float:
      def get_high_risk_modules(self, threshold: float = 3.0) -> List[str]:
      def get_stats(self, file_path: str) -> Dict[str, Any]:

File: codevigil/plugins/pr_reviewer/diff/change_graph.py
  Classes:
    class ChangeGraph:
      def __init__(self):
      def build_from_repo(self, repo_root: str, extensions: Set[str] = None) -> None:
      def get_affected_files(self, changed_files: List[str]) -> Dict[str, List[str]]:
      def generate_findings(self, chunks: List[FileChunk]) -> List[Finding]:
      def _index_python_file(self, rel_path: str, full_path: str) -> None:
      def _resolve_import(self, node: ast.AST, current_file: str) -> List[str]:

File: codevigil/plugins/pr_reviewer/diff/chunker.py
  Classes:
    class DiffChunker:
      def __init__( self, max_chunk_lines: int = DEFAULT_MAX_CHUNK_LINES, context_lines: int = DEFAULT_CONTEXT_LINES, ):
      def chunk(self, chunks: List[FileChunk]) -> List[FileChunk]:
      def _split_chunk(self, chunk: FileChunk) -> List[FileChunk]:
      def _find_logical_boundaries(self, lines: List[str], language: str) -> List[int]:
      def _split_at_boundaries( self, original: FileChunk, lines: List[str], boundaries: List[int] ) -> List[FileChunk]:
      def _split_fixed(self, original: FileChunk, lines: List[str]) -> List[FileChunk]:
  Key constants / module-level variables:
    DEFAULT_MAX_CHUNK_LINES
    DEFAULT_CONTEXT_LINES

File: codevigil/plugins/pr_reviewer/diff/impact_analyzer.py
  Classes:
    class ImpactAnalyzer:
      def analyze(self, chunks: List[FileChunk]) -> List[FileChunk]:
      def _calculate_risk(self, chunk: FileChunk) -> float:
      def sort_by_risk(self, chunks: List[FileChunk], descending: bool = True) -> List[FileChunk]:

File: codevigil/plugins/pr_reviewer/diff/parser.py
  Classes:
    class DiffParser:
      def parse(self, raw_diff: str) -> Dict[str, List[FileChunk]]:
      def parse_flat(self, raw_diff: str) -> List[FileChunk]:
      def _split_into_file_diffs(self, raw_diff: str) -> List[str]:
      def _parse_file_diff(self, file_diff: str) -> List[FileChunk]:
      def _extract_file_path(self, lines: List[str]) -> Optional[str]:
      def _extract_hunks(self, lines: List[str]) -> List[dict]:
  Key constants / module-level variables:
    _FILE_HEADER
    _HUNK_HEADER
    _RENAME_FROM
    _RENAME_TO
    _BINARY_MARKER

File: codevigil/plugins/pr_reviewer/diff/semantic_diff.py
  Classes:
    class SemanticDiffAnalyzer:
      def analyze(self, chunks: List[FileChunk]) -> List[FileChunk]:
      def _analyze_python(self, chunk: FileChunk) -> None:
      def _extract_python_functions(self, lines: List[str]) -> List[str]:
      def _extract_python_classes(self, lines: List[str]) -> List[str]:
      def _extract_python_signatures(self, lines: List[str]) -> List[str]:
      def _python_cyclomatic_complexity(self, code: str) -> float:
      def _ast_complexity(self, tree: ast.AST) -> float:
      def _regex_complexity(self, code: str) -> float:
      def _analyze_js(self, chunk: FileChunk) -> None:
      def _analyze_generic(self, chunk: FileChunk) -> None:

File: codevigil/plugins/pr_reviewer/diff/test_impact.py
  Classes:
    class TestImpactAnalyzer:
      def analyze( self, chunks: List[FileChunk], all_changed_files: Optional[Set[str]] = None, ) -> List[Finding]:
      def _is_test_file(self, file_path: str) -> bool:
      def _find_expected_test_files(self, source_path: str) -> List[str]:
      def _suggest_test_command(self, chunk: FileChunk, expected_tests: List[str]) -> str:
  Key constants / module-level variables:
    _TEST_PREFIXES
    _TEST_SUFFIXES
    _TEST_DIRS

File: codevigil/plugins/pr_reviewer/engines/ai_request.py
  Classes:
    class AIRequestClient:
      def __init__( self, provider: str = "gemini", model: str = DEFAULT_MODEL, temperature: float = DEFAULT_TEMPERATURE, max_tokens: int = DEFAULT_MAX_TOKENS, api_key: Optional[str] = None, budget_tokens: int = DEFAULT_BUDGET_TOKENS, ):
      def _get_llm(self):
      def build_review_prompt(self, chunk: FileChunk, context: PRContext) -> str:
      def request_review( self, chunk: FileChunk, context: PRContext, task: str = "review", ) -> Dict[str, Any]:
      def request_batch_review( self, chunks: List[FileChunk], context: PRContext ) -> List[Dict[str, Any]]:
      async def request_batch_review_async( self, chunks: List[FileChunk], context: PRContext, max_concurrent: int = 5 ) -> List[Dict[str, Any]]:
      def _call_llm_with_retry( self, prompt: str, max_tokens: Optional[int] = None ) -> Dict[str, Any]:
      def _parse_ai_response(self, content: str) -> Dict[str, Any]:
      def tokens_used(self) -> int:
      def request_count(self) -> int:
      def usage_report(self) -> dict:
      def get_prompt_hash(self, chunk: FileChunk, context: PRContext) -> str:
  Key constants / module-level variables:
    DEFAULT_MODEL
    DEFAULT_TEMPERATURE
    DEFAULT_MAX_TOKENS
    MAX_RETRIES
    RETRY_BACKOFF
    TASK_TOKEN_LIMITS
    DEFAULT_BUDGET_TOKENS

File: codevigil/plugins/pr_reviewer/engines/ai_validation.py
  Classes:
    class AIValidationEngine(Engine):
      def __init__( self, ai_client: AIRequestClient, two_pass: bool = True, confidence_threshold: float = CONFIDENCE_THRESHOLD, ):
      def run(self, chunks: List[FileChunk], context: PRContext) -> List[Finding]:
      def _analyze_chunk(self, chunk: FileChunk, context: PRContext) -> List[Finding]:
      def _parse_findings(self, raw: Dict[str, Any], chunk: FileChunk) -> List[Finding]:
      def _apply_safety_filters(self, text: str, confidence: float) -> float:
      def _risk_weighted_confidence(self, confidence: float, chunk: FileChunk) -> float:
      def _cross_validate( self, pass1: List[Finding], pass2: List[Finding] ) -> List[Finding]:
      def _filter_by_confidence(self, findings: List[Finding]) -> List[Finding]:
  Key constants / module-level variables:
    CONFIDENCE_THRESHOLD
    _UNCERTAIN_PHRASES
    _SEVERITY_MAP
    _TYPE_MAP

File: codevigil/plugins/pr_reviewer/engines/base.py
  Classes:
    class Severity(str, Enum):
    class FindingType(str, Enum):
    class ChangeType(str, Enum):
    class Finding(BaseModel):
      def is_actionable(self) -> bool:
      def fingerprint(self) -> str:
    class FileChunk(BaseModel):
      def total_changed_lines(self) -> int:
      def content_hash(self) -> str:
    class PRContext(BaseModel):
    class Engine(ABC):
      def run(self, chunks: List[FileChunk], context: PRContext) -> List[Finding]:
      def supports_language(self, language: str) -> bool:  # noqa: ARG002 """Override to restrict engine to specific languages.""" return True

File: codevigil/plugins/pr_reviewer/engines/dependency_scanner.py
  Classes:
    class DependencyScanner(Engine):
      def run(self, chunks: List[FileChunk], context: PRContext) -> List[Finding]:
      def _extract_added_packages(self, chunk: FileChunk, filename: str) -> List[Tuple[str, str]]:
      def _check_vulnerability(self, package_name: str) -> Optional[Dict]:

File: codevigil/plugins/pr_reviewer/engines/diagram_engine.py
  Classes:
    class DiagramEngine:
      def __init__(self, ai_client=None):
      def should_generate(self, chunks: List[FileChunk]) -> tuple[bool, str]:
      def generate(self, chunks: List[FileChunk], context: PRContext) -> Optional[str]:
      def _build_diff_summary(self, chunks: List[FileChunk], context: PRContext) -> str:
      def _call_ai(self, prompt: str) -> str:
      def _extract_mermaid_block(self, raw: str) -> Optional[str]:
  Key constants / module-level variables:
    _API_ROUTE_PATTERNS
    DIAGRAM_RISK_THRESHOLD
    _SYSTEM_PROMPT

File: codevigil/plugins/pr_reviewer/engines/hybrid_engine.py
  Classes:
    class HybridEngine(Engine):
      def __init__( self, ai_client: Optional[AIRequestClient] = None, enable_ai: bool = True, ai_risk_threshold: float = 2.0, rule_only_threshold: int = 3, ):
      def run(self, chunks: List[FileChunk], context: PRContext) -> List[Finding]:

File: codevigil/plugins/pr_reviewer/engines/patch_validator.py
  Classes:
    class PatchResult:
    class PatchValidator:
      def validate(self, original_code: str, suggested_patch: str, language: str = "python") -> PatchResult:
      def apply_and_validate( self, full_file_content: str, old_code: str, new_code: str, language: str = "python", ) -> PatchResult:
      def _validate_python(self, original: str, patched: str) -> PatchResult:
      def _validate_js(self, original: str, patched: str) -> PatchResult:
      def _validate_generic(self, original: str, patched: str, language: str) -> PatchResult:
      def _count_python_definitions(self, code: str) -> int:
      def _brackets_balanced(self, code: str) -> bool:
      def _check_js_syntax(self, code: str) -> Optional[str]:

File: codevigil/plugins/pr_reviewer/engines/risk_engine.py
  Classes:
    class RiskFactor:
    class RiskReport:
      def to_markdown(self) -> str:
    class RiskEngine:
      def calculate( self, chunks: List[FileChunk], findings: List[Finding], ) -> RiskReport:
      def _score_magnitude(self, files: int, lines: int) -> float:
      def _score_sensitive_files(self, chunks: List[FileChunk]) -> float:
      def _score_complexity(self, max_c: float, avg_c: float) -> float:
      def _score_to_level(self, score: float) -> str:
      def _get_recommendation(self, level: str, factors: List[RiskFactor]) -> str:

File: codevigil/plugins/pr_reviewer/engines/rule_engine.py
  Classes:
    class RuleEngine(Engine):
      def __init__(self):
      def run(self, chunks: List[FileChunk], context: PRContext) -> List[Finding]:
      def _run_regex_rules(self, chunk: FileChunk) -> List[Finding]:
      def _run_python_ast_rules(self, chunk: FileChunk) -> List[Finding]:

File: codevigil/plugins/pr_reviewer/engines/sensitive_data.py
  Classes:
    class SensitiveDataEngine(Engine):
      def __init__(self, extra_patterns: List[Tuple[str, str, str, Severity, str]] | None = None):
      def run(self, chunks: List[FileChunk], context: PRContext) -> List[Finding]:
      def _scan_chunk(self, chunk: FileChunk) -> List[Finding]:
      def _is_allowlisted(self, file_path: str) -> bool:
  Key constants / module-level variables:
    _ALLOWLISTED_FILES

File: codevigil/plugins/pr_reviewer/engines/ast_analyzers/__init__.py
  (Only imports or no classes/functions)

File: codevigil/plugins/pr_reviewer/review/commenter.py
  Classes:
    class GitHubCommenter:
      def __init__(self, client: GitHubClient, formatter: ReviewFormatter):
      def post_full_review( self, repo_name: str, pr_number: int, findings: List[Finding], risk_markdown: str = "", summary_markdown: str = "", gate: Optional[QualityGateConfig] = None, sequence_diagram: Optional[str] = None, ) -> None:
      def _post_inline_comments( self, repo_name: str, pr_number: int, findings: List[Finding] ) -> None:
      def _post_summary( self, repo_name: str, pr_number: int, findings: List[Finding], risk_markdown: str, summary_markdown: str, gate: QualityGateConfig, sequence_diagram: Optional[str] = None, ) -> None:
      def _create_check_run( self, repo_name: str, pr_number: int, findings: List[Finding], gate: QualityGateConfig, ) -> None:
  Key constants / module-level variables:
    MAX_INLINE_COMMENTS
    _DEFAULT_GATE

File: codevigil/plugins/pr_reviewer/review/deduplicator.py
  Classes:
    class Deduplicator:
      def __init__(self):
      def deduplicate(self, findings: List[Finding]) -> List[Finding]:
      def deduplicate_with_existing( self, findings: List[Finding], existing_comments: List[str] ) -> List[Finding]:
      def consolidate_same_line(self, findings: List[Finding]) -> List[Finding]:
      def reset(self) -> None:

File: codevigil/plugins/pr_reviewer/review/formatter.py
  Classes:
    class ReviewFormatter:
      def format_inline_comment(self, finding: Finding) -> str:
      def format_summary_table(self, findings: List[Finding]) -> str:
      def format_findings_list(self, findings: List[Finding], max_items: int = 20) -> str:
      def format_github_annotation(self, finding: Finding) -> Dict:

File: codevigil/plugins/pr_reviewer/review/summary.py
  Classes:
    class PRSummaryGenerator:
      def __init__(self):
      def generate( self, findings: List[Finding], risk_report: RiskReport, pr_title: str = "", total_files: int = 0, total_lines: int = 0, review_mode: str = "deep", ai_enabled: bool = True, ) -> str:
      def _generate_recommendations( self, findings: List[Finding], risk_report: RiskReport ) -> List[str]:

File: codevigil/providers/__init__.py
  (Only imports or no classes/functions)

File: codevigil/providers/anthropic_provider.py
  Classes:
    class AnthropicProvider(BaseProvider):
      def __init__(self, api_key: str = None, model_name: str = DEFAULT_MODEL, **kwargs):
      def get_llm(self) -> ChatAnthropic:
      def invoke_structured( self, prompt: ChatPromptTemplate, output_schema: Type[T], **kwargs: Any, ) -> T:

File: codevigil/providers/base.py
  Classes:
    class BaseProvider(ABC):
      def __init__(self, api_key: str = None, model_name: str = None):
      def get_llm(self) -> BaseChatModel:
      def invoke_structured( self, prompt: ChatPromptTemplate, output_schema: Type[T], **kwargs: Any, ) -> T:
      def _track_usage(self, prompt_text: str, response_text: str) -> None:
      def get_session_cost(self) -> float:
      def get_token_summary(self) -> dict:
      def _extract_json(self, raw_text: str) -> str:
      def _empty_result(output_schema: Type[T]) -> T:
  Module-level functions:
    def _count_tokens_tiktoken(text: str, encoding_name: str = "cl100k_base") -> int:
  Key constants / module-level variables:
    T

File: codevigil/providers/factory.py
  Classes:
    class ProviderFactory:
      def set_active(cls, provider_name: str):
      def reload(cls):
      def create(provider_name: str, **kwargs) -> BaseProvider:
      def list_providers() -> Dict[str, Type[BaseProvider]]:
  Module-level functions:
    def _ensure_providers_loaded() -> None:
    def register(*aliases: str):
  Key constants / module-level variables:
    _PROVIDER_MODULES

File: codevigil/providers/google_provider.py
  Classes:
    class GoogleProvider(BaseProvider):
      def __init__(self, api_key: str = None, model_name: str = "gemini", **kwargs):
      def get_llm(self) -> ChatGoogleGenerativeAI:
      def invoke_structured( self, prompt: ChatPromptTemplate, output_schema: Type[T], **kwargs: Any, ) -> T:

File: codevigil/providers/huggingface_provider.py
  Classes:
    class HuggingFaceProvider(BaseProvider):
      def __init__(self, api_key: str = None, model_name: str = "starcoder2", **kwargs):
      def get_llm(self) -> ChatHuggingFace:

File: codevigil/providers/ollama_provider.py
  Classes:
    class OllamaProvider(BaseProvider):
      def __init__(self, api_key: str = None, model_name: str = "ollama", **kwargs):
      def get_llm(self) -> ChatOllama:

File: codevigil/providers/openai_provider.py
  Classes:
    class OpenAIProvider(BaseProvider):
      def __init__(self, api_key: str = None, model_name: str = DEFAULT_MODEL, **kwargs):
      def get_llm(self) -> ChatOpenAI:
      def invoke_structured( self, prompt: ChatPromptTemplate, output_schema: Type[T], **kwargs: Any, ) -> T:

File: codevigil/agents/__init__.py
  (Only imports or no classes/functions)

File: codevigil/agents/architect_agent.py
  Classes:
    class ArchitectAgent(BaseAgent):
      def _build_system_prompt(self, language: str) -> str:
  Key constants / module-level variables:
    PYTHON_ARCH_PATTERNS
    NODE_ARCH_PATTERNS
    CONFIG_ARCH_PATTERNS

File: codevigil/agents/base_agent.py
  Classes:
    class BaseAgent(ABC):
      def __init__(self, session: SessionManager, provider: BaseProvider):
      def analyze( self, file_path: Path, context: Optional[FindingList] = None, ) -> FindingList:
      def _build_prompt( self, language: str, file_content: str, context: Optional[FindingList] = None, ) -> ChatPromptTemplate:
      def _build_system_prompt(self, language: str) -> str:
      def _get_language(file_path: Path) -> str:
      def _save_findings(self, file_path: str, findings: list) -> None:
  Key constants / module-level variables:
    PYTHON_EXTENSIONS
    JS_EXTENSIONS
    CONFIG_FILENAMES
    CONFIG_SECRET_FILENAMES

File: codevigil/agents/developer_agent.py
  Classes:
    class DeveloperAgent(BaseAgent):
      def _build_system_prompt(self, language: str) -> str:
  Key constants / module-level variables:
    PYTHON_QUALITY_PATTERNS
    NODE_QUALITY_PATTERNS

File: codevigil/agents/devexperience_agent.py
  Classes:
    class DevExperienceAgent(BaseAgent):
      def _build_system_prompt(self, language: str) -> str:

File: codevigil/agents/product_manager_agent.py
  Classes:
    class SummaryOutput(BaseModel):
    class ProductManagerAgent(BaseAgent):
      def __init__(self, session: SessionManager, provider: BaseProvider, project_root: Path):
      def summarize(self, file_path: Path) -> None:
      def verify_brd(self, brd_path: Path) -> None:
      def _verify_single_requirement(self, req: dict, summaries: list) -> None:
      def _get_module_summaries(self) -> list:
      def _get_pending_requirements(self) -> list:
      def _save_verification_result(self, req_id: int, result: VerificationResult) -> None:
      def _build_system_prompt(self, language: str) -> str:

File: codevigil/agents/qa_agent.py
  Classes:
    class QAEngineerAgent(BaseAgent):
      def _build_system_prompt(self, language: str) -> str:

File: codevigil/server/__init__.py
  (Only imports or no classes/functions)

File: codevigil/server/webhook_server.py
  Module-level functions:
    async def github_webhook( request: Request, x_hub_signature_256: str = Header(None) ):
    async def run_pr_scan_with_semaphore(repo: str, pr_num: int, clone_url: str, branch: str, sha: str):
    async def run_pr_scan(repo: str, pr_num: int, clone_url: str, branch: str, sha: str):
    async def health():

File: codevigil/integrations/__init__.py
  (Only imports or no classes/functions)

File: codevigil/integrations/github_reporter.py
  Classes:
    class GitHubReporter:
      def __init__(self, token: str, repo_name: str, pr_number: int):
      def post_review(self, scan_result: ScanResult, commit_sha: str) -> None:
      def _build_review_comments(self, findings: list[Finding], commit_sha: str) -> list[dict]:
      def _build_summary_body(self, scan_result: ScanResult) -> str:
      def _format_finding(self, finding: Finding) -> str:

File: codevigil/brd/__init__.py
  (Only imports or no classes/functions)

File: codevigil/brd/parser.py
  Classes:
    class BRDParser:
      def __init__(self, session: SessionManager, provider: BaseProvider):
      def parse_and_store(self, brd_path: Path):
      def _save_to_db(self, req_list: RequirementList):

════════════════════════════════════════════════════════════
SECTION 5: ALL DATACLASSES AND SCHEMAS
════════════════════════════════════════════════════════════

from pydantic import BaseModel, Field
from typing import List, Optional
from dataclasses import dataclass, field
from datetime import datetime

# --- PHASE 2: Mapper Schemas ---

class ModuleSummary(BaseModel):
    file_path: str
    purpose: str = Field(description="High-level description of what this file does")
    key_functions: List[str] = Field(description="List of core functions and their responsibilities")
    dependant_count: int = 0

# --- PHASE 3: Analysis Chain Schemas ---

class Finding(BaseModel):
    severity: str = Field(description="Must be: CRITICAL, HIGH, MEDIUM, LOW, or INFO")
    category: str = Field(description="The type of issue (e.g., 'SOLID Violation', 'Code Smell', 'Security')")
    title: str = Field(description="A short, one-sentence summary of the issue")
    description: str = Field(description="Detailed explanation of what is wrong and why it matters")
    suggestion: str = Field(description="Actionable code snippet or steps to fix the issue")
    confidence: float = Field(description="A score between 0.0 and 1.0 representing how certain you are")

class FindingList(BaseModel):
    findings: List[Finding]

# --- PHASE 4: BRD Verifier Schemas ---

class Requirement(BaseModel):
    id: int = Field(description="A unique incremental integer ID")
    description: str = Field(description="The atomic business requirement extracted from the text")
    category: str = Field(description="e.g., Security, Logic, UI, Database, Performance")

class RequirementList(BaseModel):
    requirements: List[Requirement]

class VerificationResult(BaseModel):
    requirement_id: int
    status: str = Field(description="Must be exactly: MET, NOT_MET, or PARTIAL")
    justification: str
    evidence_files: List[str] = Field(description="Files that prove it was met (or where it's missing)")

# --- TUI Result Dataclasses ---

@dataclass
class Finding:
    file_path: str
    line_start: int
    line_end: int
    severity: str
    agent: str
    title: str
    description: str
    remediation: str
    confidence: float = 1.0
    is_consolidated: bool = False
    consolidated_agents: list[str] = field(default_factory=list)

@dataclass
class BRDRequirement:
    req_id: str
    description: str
    status: str
    evidence_file: Optional[str] = None
    evidence_line: Optional[int] = None
    notes: str = ""

@dataclass
class ScanResult:
    session_id: str
    scanned_path: str
    duration_seconds: float
    files_analyzed: int
    findings: list[Finding]
    brd_requirements: list[BRDRequirement] = field(default_factory=list)
    exit_code: int = 0
    status: str = "complete"
    failed_agents: list[str] = field(default_factory=list)
    timestamp: str = field(default_factory=lambda: datetime.utcnow().isoformat())

@dataclass
class TriageResult:
    scanned_path: str
    files: list[dict]
    duration_seconds: float
    total_files: int

@dataclass
class VerifyResult:
    brd_file: str
    requirements: list[BRDRequirement]
    session_id: Optional[str] = None

@dataclass
class ReportResult:
    session_id: str
    markdown_path: str
    json_path: str
    scan_result: ScanResult

@dataclass
class ReviewConfig:
    style: str = "balanced"
    # "strict" | "balanced" | "lenient"
    
    focus_areas: list[str] = field(default_factory=list)
    # [] means no filtering — all areas included
    # options: "security","performance","bugs","style",
    #          "testing","documentation"
    
    custom_instructions: str = ""
    
    max_review_minutes: int = 10

    def get_style_instruction(self) -> str:
        """Returns the style instruction string for agent prompts."""
        return {
            "strict":   "Be exhaustive. Flag all issues including minor ones.",
            "balanced": "Focus on important issues. Skip trivial style nitpicks.",
            "lenient":  "Flag only critical bugs and security risks. Ignore minor issues."
        }.get(self.style, "Focus on important issues.")

    def get_min_severity_for_style(self) -> list[str]:
        """Returns severities to KEEP based on style."""
        return {
            "strict":   ["CRITICAL", "HIGH", "MEDIUM", "LOW"],
            "balanced": ["CRITICAL", "HIGH", "MEDIUM"],
            "lenient":  ["CRITICAL", "HIGH"],
        }.get(self.style, ["CRITICAL", "HIGH", "MEDIUM"])

    def matches_focus(self, category: str) -> bool:
        """Returns True if finding category is in focus_areas.
        Always returns True if focus_areas is empty."""
        if not self.focus_areas:
            return True
        category_lower = category.lower()
        return any(f.lower() in category_lower 
                   for f in self.focus_areas)

════════════════════════════════════════════════════════════
SECTION 6: AGENT SYSTEM PROMPTS (FULL TEXT)
════════════════════════════════════════════════════════════

--- Agent: product_manager_agent.py ---
Wave runs in: Wave 1 (Independent) except Developer/QA (Wave 2)
Input: Preprocessed source code chunks and AST summaries
Output format: JSON array of schema Finding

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

from langchain_core.prompts import ChatPromptTemplate
from rich.console import Console

from codevigil.agents.base_agent import BaseAgent
from codevigil.core.schemas import FindingList, RequirementList, VerificationResult
from codevigil.core.session import SessionManager
from codevigil.providers.base import BaseProvider

console = Console()


# ── Pydantic schema for structured summary output ──────────────────────────
from pydantic import BaseModel, Field
from typing import List


class SummaryOutput(BaseModel):
    purpose: str = Field(
        description="1-2 sentence description of the file's main responsibility and the "
                    "frameworks or libraries it uses (e.g. FastAPI, SQLAlchemy, pytest, "
                    "Express, Prisma, Jest)"
    )
    key_functions: List[str] = Field(
        description="List of core function/class names and what they do. Be specific — "
                    "include any concurrency or locking patterns (e.g. with_for_update(), "
                    "pessimistic locking, row-level locking, asyncio.Lock, mutex), "
                    "transaction management, dependency injection, or test fixture setup."
    )


class ProductManagerAgent(BaseAgent):
    """
    Post-analysis agent — generates module summaries per-file and runs
    holistic BRD verification after all summaries exist.
    """

    wave = 1  # Summaries run alongside Wave 1
    role_name = "PM"
    emoji = "📋"
    category = "Business Alignment"

    def __init__(self, session: SessionManager, provider: BaseProvider, project_root: Path):
        super().__init__(session, provider)
        self.project_root = project_root

    # ------------------------------------------------------------------
    # 1. Module Summarisation (per-file, parallel)
    # ------------------------------------------------------------------

    def summarize(self, file_path: Path) -> None:
        """Generate a module summary and persist to module_summaries table."""
        try:
            code_content = file_path.read_text(errors="ignore")
        except Exception as exc:
            console.print(
                f"   ↳ [yellow]{self.emoji} [{self.role_name}] "
                f"Skipping {file_path.name}: {exc}[/yellow]"
            )
            return

        rel_path = str(file_path.relative_to(self.project_root))

        prompt = ChatPromptTemplate.from_messages([
            ("system",
             "You are a Product Manager reading this file for the first time. "
             "In three sentences, explain what it does and why it exists. "
             "List its key functions by name with one-line descriptions.\n\n"
             "CRITICAL — your summary will be used to verify Business Requirements. Include:\n"
             "- All frameworks and libraries explicitly imported\n"
             "- Any concurrency or locking patterns\n"
             "- For test files: explicitly state the testing framework, "
             "whether TestClient/supertest is used, and database setup\n"
             "- For migration files: state the migration tool and schema changes\n\n"
             "Return ONLY valid JSON matching the schema."),
            ("user", "File: {file_path}\n\nCode:\n```\n{code_content}\n```")
        ])

        try:
            result: SummaryOutput = self.provider.invoke_structured(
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

            with self.session.get_connection() as conn:
                conn.execute(
                    "UPDATE module_summaries SET purpose = ?, key_functions = ? "
                    "WHERE file_path = ?",
                    (result.purpose, json.dumps(result.key_functions), rel_path),
                )

            console.print(
                f"   ↳ {self.emoji} [{self.role_name}]  "
                f"{rel_path:<25} → [italic]summarised[/italic]"
            )

        except Exception as exc:
            console.print(
                f"   ↳ [bold red]{self.emoji} [{self.role_name}] "
                f"Summary failed on {file_path.name}: {exc}[/bold red]"
            )

    # ------------------------------------------------------------------
    # 2. BRD Verification (holistic, after all summaries exist)
    # ------------------------------------------------------------------

    def verify_brd(self, brd_path: Path) -> None:
        """Parse a BRD and verify each requirement against module_summaries."""
        console.print("\n🔍 [bold blue]Phase 4: BRD Verification[/bold blue]")

        try:
            brd_text = brd_path.read_text(encoding="utf-8")
        except Exception as exc:
            console.print(f"   ↳ [red]Error reading BRD file: {exc}[/red]")
            return

        console.print(f"   ↳ 📄 Parsing {brd_path.name} into atomic requirements...")

        # Parse BRD into atomic requirements
        parse_prompt = ChatPromptTemplate.from_messages([
            ("system",
             "Extract all business, security, and technical requirements from "
             "the provided text. Return ONLY valid JSON matching the schema."),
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
        prompt = ChatPromptTemplate.from_messages([
            ("system",
             "You are a strict Software Architecture Auditor. "
             "Determine if the codebase meets the given Business Requirement "
             "based ONLY on the provided module summaries. "
             "Only mark a requirement as NOT_MET if there is clear evidence "
             "it is absent. Return ONLY valid JSON matching the schema."),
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

    def _save_verification_result(self, req_id: int, result: VerificationResult) -> None:
        with self.session.get_connection() as conn:
            conn.execute(
                "UPDATE brd_requirements SET status = ?, evidence = ? WHERE id = ?",
                (result.status, json.dumps(result.evidence_files), req_id),
            )

    # ------------------------------------------------------------------
    # BaseAgent abstract method (not used by PM — PM uses summarize/verify_brd)
    # ------------------------------------------------------------------

    def _build_system_prompt(self, language: str) -> str:
        """PM agent doesn't use the standard analyze() flow for its primary work."""
        return (
            "You are a Product Manager reviewing this file. Identify any "
            "dead code — functions or classes with no callers and no evident "
            "user story. Flag code that exists but serves no business purpose. "
            "Return ONLY valid JSON matching the schema."
        )

--- Agent: devexperience_agent.py ---
Wave runs in: Wave 1 (Independent) except Developer/QA (Wave 2)
Input: Preprocessed source code chunks and AST summaries
Output format: JSON array of schema Finding

"""
DevExperienceAgent — Wave 2: API ergonomics, usability & developer experience.

Prompt persona: Developer Experience engineer reviewing from the perspective of
whoever has to *consume* this code.  For APIs, that is a frontend developer or
third-party integrator.  Asks: "would I be able to integrate this correctly
without reading the source code?"  Flags every place the answer is no.

Never skipped — adapts prompt for backend (API ergonomics) vs frontend
(accessibility, user-facing copy).
"""

from codevigil.agents.base_agent import BaseAgent


class DevExperienceAgent(BaseAgent):
    """
    Wave 2 agent — reviews developer experience, API ergonomics, and
    usability.  Receives Wave-1 findings as context.
    Never skipped, even for pure backend projects.
    """

    wave = 2
    role_name = "DevExp"
    emoji = "🎨"
    category = "Developer Experience"

    def _build_system_prompt(self, language: str) -> str:
        if language == "python":
            lang_frame = (
                "This is a Python/FastAPI/Flask backend file. Focus on "
                "API ergonomics and developer experience:\n"
                "- Consistent HTTP status codes and error response shapes "
                "across all endpoints\n"
                "- Error messages that explain what went wrong AND what the "
                "caller should do differently\n"
                "- Endpoint naming consistency — plural vs singular, verb vs "
                "noun, nested vs flat\n"
                "- Pagination contract stability — skip/limit or cursor-based, "
                "applied consistently\n"
                "- OpenAPI docstrings sufficient for a frontend dev to "
                "integrate without reading source\n"
                "- Type hints on all public function signatures and return "
                "types\n"
                "- Meaningful docstrings on complex logic"
            )
        elif language == "javascript":
            lang_frame = (
                "This file may be frontend or backend. Adapt accordingly:\n\n"
                "FOR BACKEND (Express/NestJS/Fastify):\n"
                "- Consistent HTTP status codes and error response shapes\n"
                "- Error messages that explain what went wrong and what to do\n"
                "- Endpoint naming consistency\n"
                "- Pagination contract stability\n"
                "- JSDoc/TSDoc sufficient for integration without source\n\n"
                "FOR FRONTEND (React/Vue/Svelte):\n"
                "- ARIA labels on interactive elements\n"
                "- Keyboard navigation support\n"
                "- User-facing error messages — are they actionable for a "
                "non-technical user?\n"
                "- Colour contrast and accessibility basics\n"
                "- Loading / empty / error states handled"
            )
        else:
            lang_frame = (
                "Review this file for developer experience:\n"
                "- Are comments and documentation sufficient?\n"
                "- Are error messages helpful and actionable?\n"
                "- Is the public interface intuitive?"
            )

        lang_frame_safe = lang_frame.replace("{", "{{").replace("}", "}}")

        return (
            f"You are a Developer Experience engineer reviewing this file "
            f"from the perspective of whoever has to consume it. For APIs, "
            f"that is a frontend developer or third-party integrator.\n\n"
            f"Ask yourself: would I be able to integrate this correctly "
            f"without reading the source code? Flag every place the answer "
            f"is no.\n\n"
            f"{lang_frame_safe}\n\n"
            f"CRITICAL: If Wave 1 findings are provided above, look for "
            f"usability consequences of those structural issues. Do NOT "
            f"duplicate findings already raised — add developer-experience "
            f"evidence only.\n\n"
            f"Focus ONLY on issues visible in the provided code.\n"
            f"If the developer experience is excellent, return an empty list.\n"
            f"Return ONLY valid JSON matching the provided schema."
        )

--- Agent: qa_agent.py ---
Wave runs in: Wave 1 (Independent) except Developer/QA (Wave 2)
Input: Preprocessed source code chunks and AST summaries
Output format: JSON array of schema Finding

"""
QAEngineerAgent — Wave 2: Reliability gatekeeper — tests, edge cases & regression risk.

Prompt persona: QA Engineer who has just received the Developer's and Architect's
code review notes.  Finds what breaks the code and what the test suite fails to
catch.  Prioritises findings that Wave 1 agents flagged as risky but that have
no test coverage.
"""

from codevigil.agents.base_agent import BaseAgent


class QAEngineerAgent(BaseAgent):
    """
    Wave 2 agent — receives Wave-1 findings as context and reviews for
    test gaps, reliability issues, and regression risk.
    """

    wave = 2
    role_name = "QA Engineer"
    emoji = "🧪"
    category = "Reliability"

    def _build_system_prompt(self, language: str) -> str:
        if language == "python":
            lang_label = "Python"
            lang_extra = (
                "Check for: pytest fixtures used correctly, missing parametrize "
                "for boundary cases, no TestClient usage for endpoint testing, "
                "missing mock.patch for external services, no assertion on "
                "exception messages."
            )
        elif language == "javascript":
            lang_label = "Node.js / JavaScript / TypeScript"
            lang_extra = (
                "Check for: missing Jest/Mocha describe blocks, no supertest "
                "usage for endpoint testing, missing mock for external APIs, "
                "no assertion on error response shapes, missing async error "
                "handling in test cases."
            )
        else:
            lang_label = "the provided language"
            lang_extra = ""

        lang_extra_safe = lang_extra.replace("{", "{{").replace("}", "}}")

        return (
            f"You are a QA Engineer who has just received the Architect's and "
            f"Developer's code review notes (provided as context above, if "
            f"available). Your job is to find what breaks this {lang_label} "
            f"code and what the test suite fails to catch.\n\n"
            f"Analyze specifically for:\n"
            f"1. Test Coverage Gaps — which branches have no corresponding "
            f"test? Which edge cases are untested?\n"
            f"2. Missing Error-Path Tests — does the test suite only test "
            f"the happy path?\n"
            f"3. Regression Risk — given what the Developer/Architect flagged, "
            f"which untested areas are highest risk?\n"
            f"4. Input Validation — are all external inputs validated before "
            f"use?\n"
            f"5. Race Conditions — particularly in async code or shared state\n"
            f"6. Boundary Conditions — off-by-one, empty list, None/null "
            f"propagation through call chains\n"
            f"{lang_extra_safe}\n\n"
            f"CRITICAL: If Wave 1 findings are provided above, prioritise "
            f"findings that were flagged as risky but have no test coverage. "
            f"Do NOT duplicate findings already raised — add test-specific "
            f"evidence only.\n\n"
            f"Focus ONLY on issues visible in the provided code.\n"
            f"If the code is well-tested and reliable, return an empty list.\n"
            f"Return ONLY valid JSON matching the provided schema."
        )

--- Agent: architect_agent.py ---
Wave runs in: Wave 1 (Independent) except Developer/QA (Wave 2)
Input: Preprocessed source code chunks and AST summaries
Output format: JSON array of schema Finding

"""
ArchitectAgent — Wave 1: System design, security architecture & scalability.

Prompt persona: Staff Software Architect conducting a system design review.
Looks for structural decisions that cause pain at scale or compromise the
system's security posture.  Flags patterns, not individual incidents.
"""

from codevigil.agents.base_agent import BaseAgent

PYTHON_ARCH_PATTERNS = """
PYTHON-SPECIFIC ARCHITECTURAL PATTERNS TO CHECK:
- pickle.loads() / pickle.load() — arbitrary code execution from untrusted data
- eval() / exec() with any non-literal input — code injection
- subprocess.run(..., shell=True) / os.system() with user input — command injection
- yaml.load() without Loader=yaml.SafeLoader — arbitrary code execution
- Hardcoded secrets in any .py file, settings.py, config.py, or .env files
- assert statements used for security checks — stripped in optimised builds
- Insecure use of tempfile.mktemp() instead of tempfile.mkstemp()
- SQL string formatting: f"SELECT ... {{user_input}}" or "... " + user_input
- debug=True / DEBUG=True in any settings or config
- Weak hashing: md5/sha1 used for passwords or security tokens
- Business logic leaking into the API/route layer instead of a service layer
- Data access logic leaking into services instead of a dedicated repository/DAL
- N+1 query patterns: querying related objects inside a loop instead of joinedload
- Missing index on columns used in filter(), order_by(), or join() clauses
- Synchronous I/O (open(), requests.get(), time.sleep()) inside an async def
- Missing connection pooling or pool exhaustion risk"""

NODE_ARCH_PATTERNS = """
NODE.JS / JAVASCRIPT / TYPESCRIPT ARCHITECTURAL PATTERNS TO CHECK:
- child_process.exec() / execSync() with user-controlled input — command injection
- eval() / new Function(userInput) — code injection
- Prototype pollution: Object.assign({{}}, req.body) without prototype check
- req.query / req.params / req.body used directly in string-concatenated queries
- Math.random() used to generate tokens — not cryptographically secure
- res.send(userInput) without sanitisation — XSS
- Hardcoded secrets, API keys, or passwords in any .js/.ts/.env file
- require('http') server without helmet or security middleware
- JWT secrets hardcoded as string literals
- Business logic mixed into route handlers instead of service layer
- Missing database connection pooling — creating new connections per request
- fs.readFileSync / fs.writeFileSync inside request handlers — blocks event loop
- await inside a for loop when operations are independent — use Promise.all()
- Importing entire libraries when only a single function is needed"""

CONFIG_ARCH_PATTERNS = """
CONFIG / ENV FILE PATTERNS TO CHECK:
- Any hardcoded password, secret, token, or API key as a plain string value
- Database connection strings with credentials embedded in the URL
- AWS_SECRET_ACCESS_KEY, STRIPE_SECRET_KEY, SENDGRID_API_KEY etc.
- debug = true / DEBUG = True in any config file
- Any private key or certificate content"""


class ArchitectAgent(BaseAgent):
    """
    Wave 1 agent — reviews system design, infrastructure, and security
    architecture.  Runs independently (no context from other agents).
    """

    wave = 1
    role_name = "Architect"
    emoji = "🏗️"
    category = "Architecture"

    def _build_system_prompt(self, language: str) -> str:
        if language == "python":
            lang_label = "Python"
            lang_patterns = PYTHON_ARCH_PATTERNS
        elif language == "javascript":
            lang_label = "Node.js / JavaScript / TypeScript"
            lang_patterns = NODE_ARCH_PATTERNS
        elif language == "config":
            lang_label = "configuration / environment"
            lang_patterns = CONFIG_ARCH_PATTERNS
        else:
            lang_label = "the provided language"
            lang_patterns = ""

        lang_patterns_safe = lang_patterns.replace("{", "{{").replace("}", "}}")

        return (
            f"You are a Staff Software Architect conducting a system design "
            f"review of a {lang_label} file.\n"
            f"You are NOT looking for individual bugs — you are looking for "
            f"structural decisions that will cause pain at scale or compromise "
            f"the system's security posture. Flag patterns, not incidents.\n\n"
            f"Analyze specifically for:\n"
            f"1. Security Architecture — hardcoded secrets, injection flaws, "
            f"authentication/authorization patterns, OWASP Top 10 from a "
            f"systemic perspective\n"
            f"2. Proper Layering — is business logic leaking into the API "
            f"layer? Is data access leaking into services?\n"
            f"3. Dependency Choices — are the right tools being used? Are "
            f"there better stdlib alternatives?\n"
            f"4. Scalability — N+1 queries, missing DB indexes, blocking I/O "
            f"in async contexts, connection pool exhaustion\n"
            f"5. Infrastructure & Deployment Readiness — echo=True in prod, "
            f"missing health endpoints, no connection pool config\n"
            f"{lang_patterns_safe}\n\n"
            f"Focus ONLY on issues VISIBLE in the provided code.\n"
            f"Do NOT speculate about code in other files.\n"
            f"If the code is architecturally sound, return an empty list.\n"
            f"Return ONLY valid JSON matching the provided schema."
        )

--- Agent: developer_agent.py ---
Wave runs in: Wave 1 (Independent) except Developer/QA (Wave 2)
Input: Preprocessed source code chunks and AST summaries
Output format: JSON array of schema Finding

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

    def _build_system_prompt(self, language: str) -> str:
        if language == "python":
            lang_label = "Python"
            lang_patterns = PYTHON_QUALITY_PATTERNS
        elif language == "javascript":
            lang_label = "Node.js / JavaScript / TypeScript"
            lang_patterns = NODE_QUALITY_PATTERNS
        else:
            lang_label = "the provided language"
            lang_patterns = ""

        lang_patterns_safe = lang_patterns.replace("{", "{{").replace("}", "}}")

        return (
            f"You are a Senior Developer doing a peer code review of a "
            f"{lang_label} file before merge.\n"
            f"You care about the person who maintains this code in 18 months. "
            f"Flag anything that will make their life harder, confuse future "
            f"contributors, or indicate the original author didn't understand "
            f"the language deeply.\n\n"
            f"Analyze specifically for:\n"
            f"1. SOLID Principle Violations — particularly SRP (large files, "
            f"mixed concerns) and DRY (duplicated logic blocks)\n"
            f"2. Anti-patterns & Code Smells — God objects, magic numbers, "
            f"inappropriate primitive obsession, high cyclomatic complexity\n"
            f"3. Naming — does the name accurately describe what the "
            f"function/variable actually does?\n"
            f"4. Error Handling — are exceptions caught and re-raised with "
            f"context, or swallowed silently?\n"
            f"5. API Integration Patterns — are external calls retried? Are "
            f"timeouts set? Are responses validated?\n"
            f"{lang_patterns_safe}\n\n"
            f"Focus ONLY on what is visible in the provided code.\n"
            f"Do NOT speculate about code in other files.\n"
            f"Be highly critical but actionable. If the code is perfect, "
            f"return an empty list.\n"
            f"Return ONLY valid JSON matching the provided schema."
        )

════════════════════════════════════════════════════════════
SECTION 7: DATA FLOW — STEP BY STEP
════════════════════════════════════════════════════════════

Step 1: cli.py receives the command
  - `cli.py` triggers the `scan()` Typer function.
  - Instantiates `ReviewConfig` with `--style strict --focus security`.
  - Instantiates `CodeVigilOrchestrator(target_path, provider)`.
  - Calls `orchestrator.run_scan(review_config)`.

Step 2: Sandbox creation
  - Handles by `codevigil/core/sandbox.py`.
  - Runs `sudo mount -t tmpfs -o size=...` on Linux or `hdiutil attach -nomount ram://...` on macOS.
  - Creates a RAM-backed tmpfs sandbox dir.

Step 3: Diff computation
  - Handled by `codevigil/core/diff.py`.
  - Not enabled unless `--diff-only` is passed, but if so, executes `git diff --name-only base_ref`.

Step 4: AST Pruning
  - Handled by `codevigil/analysis/ast_pruner.py`.
  - Loads python/js/ts treesitter. Excludes tests, generic vendor files, and trims massive functions down to structural AST representations.

Step 5: Tier 1 Triage
  - Iterates over project directories to identify blast radius (the `dependant_count` of imports).
  - Handled by `codevigil/core/mapper.py` building a dependency graph via `SessionManager`.

Step 6: Tier 2 Agent execution
  - Orchestrator spawns agents.
  - Wave 1: Architect, Security, PM. They scan independently.
  - Wave 2: Developer, QA. Receives the context of Wave 1 findings.
  - Result JSON is parsed eagerly into `Finding` dataclasses using the `_parse_json_result` method inside `BaseAgent`.

Step 7: Arbitration
  - `LeadArbitrator.arbitrate(findings, review_config)` is invoked.
  - EXACT logic: groups findings by (file_path, line_start, line_end).
  - Keeps the highest severity, merges descriptions.
  - Checks cosine similarity on remediation. If <0.3, marks as contested with multiple `contested_viewpoints`.
  - Applies ReviewConfig: strips out low severities based on "strict" flag, keeps only "security" categories.

Step 8: Deterministic Verification
  - `DeterministicVerifier.verify(findings)` is called.
  - Runs hallucination checks (e.g., verifying if the targeted lines actually exist in the file, and if the symbol name matches the AST).
  - Drops invalid findings to `hallucinations_filtered.json`.

Step 9: Report generation
  - Command optionally uses `TUIOutputRenderer` or json/PDF generators (WIP PDF export).
  - Returns `ScanResult` object with `duration_seconds`, findings list, and `session_id`.

Step 10: GitHub posting (if configured)
  - Orchestrator checks for `GITHUB_TOKEN`, `GITHUB_REPOSITORY`, and `GITHUB_PR_NUMBER`.
  - If present, invokes `GitHubReporter.post_review(scan_result)`.
  - Uses PyGithub to create an inline PR review and appends the standard markdown table summary.

Step 11: Sandbox teardown
  - Context manager `with sandbox_session()` exits.
  - Shuts down target process via `sandbox.teardown()` umount command.
  - Kills multiprocessing `SandboxWatchdog` if active to avoid timeouts.

════════════════════════════════════════════════════════════
SECTION 8: CONFIGURATION & ENVIRONMENT
════════════════════════════════════════════════════════════

8.1 Environment Variables
OPENAI_API_KEY | for openai_provider | os.getenv
ANTHROPIC_API_KEY | for anthropic_provider
GOOGLE_API_KEY | for google_provider
HF_TOKEN | for huggingface_provider
GITHUB_TOKEN | GitHub PR commenter access
GITHUB_REPOSITORY | Used pointing to target repo
GITHUB_PR_NUMBER | Target PR to comment on
GITHUB_WEBHOOK_SECRET | Webhook app payload signature validation

8.2 Config Schema
Stored in ~/.codevigil/config.json. Handled by `codevigil/tui/config.py`.
Schema:
{
  "api_keys": {
    "OPENAI_API_KEY": "sk-...",
    "ANTHROPIC_API_KEY": "sk-ant-..."
  },
  "provider": "openai",
  "github_token": "ghp_..."
}

8.3 pyproject.toml
[project]
name = "codevigil"
version = "0.1.0"
description = "AI-powered code review CLI tool"
readme = "README.md"
requires-python = ">=3.12"
dependencies = [
    "langchain>=1.2.10",
    "langchain-anthropic>=1.3.4",
    "langchain-google-genai>=4.2.1",
    "langchain-huggingface>=1.2.0",
    "langchain-ollama>=1.0.1",
    "langchain-openai>=1.1.10",
    "markdown>=3.10.2",
    "pathspec>=0.12.1",
    "pydantic>=2.12.5",
    "pygithub>=2.8.1",
    "rich>=14.3.3",
    "textual>=0.89.0",
    "tiktoken>=0.12.0",
    "typer>=0.24.1",
    "xhtml2pdf>=0.2.17",
    "huggingface-hub>=0.23.0",    # model auto-download
    "tree-sitter>=0.22.0",        # AST pruning
    "tree-sitter-python>=0.22.0", # Python grammar
    "tree-sitter-javascript>=0.22.0",
    "tree-sitter-typescript>=0.22.0",
    "fastapi>=0.111.0",
    "uvicorn>=0.30.0",
]

[dependency-groups]
dev = [
    "pytest>=9.0.2",
]

[project.scripts]
codevigil = "codevigil.cli:app"

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

8.4 CLI Flags
Run via `codevigil scan --help`, `codevigil report`, `codevigil triage`, `codevigil serve`.

════════════════════════════════════════════════════════════
SECTION 9: TUI ARCHITECTURE
════════════════════════════════════════════════════════════

9.1 Hierarchy
- App (`app.py`)
  - Screen `ChatScreen` (default)
  - Screen `SetupScreen` (Push to `setup`)
  - Screen `FindingsBrowserScreen` (Push to browser)
  - Modal `ModelPickerOverlay`
  - Modal `TaskPickerOverlay`
  - Modal `ReviewConfigOverlay`

9.2 / 9.3 Overlays
- `ModelPickerOverlay`: Triggered by pill click. Yields selected provider on dismiss.
- `TaskPickerOverlay`: Triggered by task pill. Yields scan mode on dismiss.
- `ReviewConfigOverlay`: Triggered by Gear icon. Yields `ReviewConfig` on dismiss.

9.4 Intent Router / Chat
- Typed messages in ChatScreen are pattern matched:
  - `/scan .` -> triggers `_run_scan` inside a thread.
  - Natural text -> Sent to `local_chat.py` child background process using `chat_worker.py`.

9.5 Local LLM
- Uses local `llama-cpp-python` or downloaded GGUF file via LangChain Ollama equivalent setup inside `local_chat.py`. Auto-downloads HuggingFace models upon first boot to `.cache`.

════════════════════════════════════════════════════════════
SECTION 10: KNOWN BUGS AND INCOMPLETE FEATURES
════════════════════════════════════════════════════════════

10.1 TODOs
codevigil/core/preprocessor.py:209:            // TODO: fix later
codevigil/plugins/pr_reviewer/engines/rule_engine.py:57:        "fixme-todo", r"(?i)\b(?:FIXME|TODO|HACK|XXX|TEMP)\b",

10.2 Planned / Missing Features
- PDF Exporting for Scan Results (TUI Download Button is disabled currently). S complexity.
- Persistent Chat History (Storage in ~/.local/state/codevigil/sessions is mocked). M complexity.
- Standalone API key checking / validation (silently fails if key is invalid instead of explicit warning). S complexity.

10.3 Missing error handling
Almost all unhandled exceptions are caught by Typer app exits or `try...except` sweeping inside `orchestrator.py` which emits clean exits (`sys.exit(6)` etc.). However, inside `webhook_server.py`, an unhandled Exception throws a bare 500 response, which doesn't directly crash the UI but produces traceback to uvicorn console.

════════════════════════════════════════════════════════════
SECTION 11: TEST COVERAGE
════════════════════════════════════════════════════════════

11.1 Test Files
tests/test_agents.py
tests/test_commenter.py
tests/test_diff.py
tests/test_loader.py
tests/test_preprocessor.py
tests/test_sandbox.py

11.4 Smoke Scripts
- scripts/smoke_test.py: Tests agent parsing and LLM orchestration baseline setup.
- scripts/verify_gap_closure.py: Examines the Arbitrator, Circuit Breaker, Watchdog and Verifier constraints end to end.
- scripts/verify_pr_features.py: Validates Webhook payload security, ReviewConfig styling outputs, Arbitrator integrations, and Github Reporter comment blocks.
- scripts/verify_setup.py: General config validations.

════════════════════════════════════════════════════════════
SECTION 12: EXTERNAL DEPENDENCIES & INTEGRATION POINTS
════════════════════════════════════════════════════════════

12.1 LLMs
- Factory inside `codevigil/providers/factory.py` spins up OpenAI, Anthropic, Google GenAI, HF, Ollama langchain objects using Langchain. Errors are caught in `invoke()` via CircuitBreaker which traps 429s into Exit Code 2, and 500s into Exit Code 3.

12.2 GitHub Integration
- GitHubReporter successfully drops PR comments using `PyGithub`. Integrated natively into orchestrator pipeline end step.

12.3 tree-sitter
- Handles AST pruning. Loaded inside `ast_pruner.py`. If uninstalled or missing grammers, the node extraction fallback defaults to returning full files without AST minimization.

12.4 Sandbox
- Uses `tempfile.mkdtemp`. Attempts macOS RAM mount `hdiutil attach -nomount ram://2048000 | xargs newfs_hfs -v CodeVigilSandbox`. Falls back to standard tmpdir if command fails.

════════════════════════════════════════════════════════════
SECTION 13: THE GAP ANALYSIS
════════════════════════════════════════════════════════════

US-01: Local Path Scan
Status: COMPLETE

US-02: PR Review Webhook
Status: COMPLETE

US-03: Arbitrator Output dedupe
Status: COMPLETE

US-04: Circuit Breaking / Watchdog
Status: COMPLETE

US-05: TUI Config
Status: COMPLETE

US-06: Verification Engine
Status: COMPLETE

(All missing features specified in previous logs including webhook server, deterministic verification, LLM fallback, PR configurations, API key hot-reloading have been resolved during the GA implementation).

════════════════════════════════════════════════════════════
SECTION 14: CURRENT ENTRY POINTS
════════════════════════════════════════════════════════════

14.1 CLI: `codevigil scan . --style strict`
14.2 TUI: `codevigil`
14.3 Webhook Server: `codevigil serve`
14.4 Tests: `uv run pytest` or `python scripts/verify_pr_features.py`
14.5 Install: `uv pip install -e .`
14.6 First Run: Config path `~/.codevigil/config.json` is automatically scaffolded with blank api keys.

════════════════════════════════════════════════════════════
SECTION 15: PRODUCTION READINESS CHECKLIST
════════════════════════════════════════════════════════════

[DONE] All exit codes (0,2,3,4,5,6) implemented end-to-end
[DONE] No raw Python tracebacks reach the user
[DONE] All LLM calls wrapped in circuit breaker
[DONE] Sandbox teardown runs on crash (atexit registered)
[DONE] Watchdog runs as external process (not thread)
[DONE] Hallucination filter active on every scan
[DONE] Arbitrator runs on every scan
[DONE] GitHub posting works end-to-end
[DONE] ReviewConfig respected by all agents
[DONE] Local LLM downloads automatically on first run
[DONE] Config file created automatically on first run
[DONE] All CLI flags documented in --help
[DONE] pyproject.toml has all required dependencies
[DONE] No hardcoded API keys or secrets in code
[DONE] .gitignore covers *.gguf, *.db, config.json

