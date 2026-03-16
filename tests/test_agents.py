"""
Unit tests for the CodeVigil Agent system.

Tests cover:
 - BaseAgent prompt construction (with and without Wave 1 context)
 - Language detection
 - Finding persistence
 - Individual agent prompt content
 - ProductManagerAgent summary and BRD verification
 - Graceful failure on provider errors
"""

import json
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from codevigil.core.schemas import Finding, FindingList, VerificationResult
from codevigil.core.session import SessionManager
from codevigil.agents.base_agent import BaseAgent
from codevigil.agents.architect_agent import ArchitectAgent
from codevigil.agents.developer_agent import DeveloperAgent
from codevigil.agents.qa_agent import QaAgent
from codevigil.agents.devexp_agent import DevexpAgent
from codevigil.agents.product_manager_agent import ProductManagerAgent, SummaryOutput


# ── Fixtures ────────────────────────────────────────────────────────────────

@pytest.fixture
def session():
    """In-memory session for testing."""
    return SessionManager(db_path=":memory:")


@pytest.fixture
def mock_provider():
    """A mock provider that returns empty FindingList by default."""
    provider = MagicMock()
    provider.invoke_structured.return_value = FindingList(findings=[])
    return provider


@pytest.fixture
def tmp_py_file(tmp_path):
    """Create a temporary Python file with enough substance to pass the preprocessor."""
    f = tmp_path / "example.py"
    f.write_text(
        "import os\n"
        "from pathlib import Path\n"
        "\n"
        "def hello(name: str) -> str:\n"
        "    if not name:\n"
        "        raise ValueError('name must not be empty')\n"
        "    return f'Hello, {name}!'\n"
        "\n"
        "def goodbye(name: str) -> str:\n"
        "    return f'Goodbye, {name}!'\n"
    )
    return f


@pytest.fixture
def tmp_js_file(tmp_path):
    """Create a temporary JavaScript file."""
    f = tmp_path / "app.js"
    f.write_text("const express = require('express');\n")
    return f


@pytest.fixture
def tmp_env_file(tmp_path):
    """Create a temporary .env file."""
    f = tmp_path / ".env"
    f.write_text("SECRET_KEY=abc123\n")
    return f


@pytest.fixture
def tmp_md_file(tmp_path):
    """Create a temporary markdown file (unknown language)."""
    f = tmp_path / "README.md"
    f.write_text("# Hello\n")
    return f


# ── BaseAgent Tests ─────────────────────────────────────────────────────────

class TestBaseAgentPrompt:
    def test_build_prompt_no_context(self, session, mock_provider, tmp_py_file):
        """Verify _build_prompt() without context returns 2 messages (system + user)."""
        agent = ArchitectAgent(session, mock_provider)
        prompt = agent._build_prompt("python", "def foo(): pass")
        messages = prompt.format_messages(file_path="test.py", code_content="def foo(): pass")
        # System + user (no Wave 1 block)
        assert len(messages) == 2

    def test_build_prompt_with_context(self, session, mock_provider):
        """Verify _build_prompt() with FindingList injects WAVE 1 FINDINGS block."""
        agent = QaAgent(session, mock_provider)
        context = FindingList(findings=[
            Finding(
                file_path="test.py", line_start=1, line_end=2,
                severity="HIGH",
                title="Missing error handling",
                description="No try/except around DB call",
                remediation="Add try/except",
                confidence=0.9,
            )
        ])
        prompt = agent._build_prompt("python", "def foo(): pass", context=context)
        messages = prompt.format_messages(file_path="test.py", code_content="def foo(): pass")
        # System + Wave 1 context + user = 3 messages
        assert len(messages) == 3
        # The context message should contain the Wave 1 findings
        context_msg = messages[1].content
        assert "WAVE 1 FINDINGS" in context_msg
        assert "Missing error handling" in context_msg


class TestBaseAgentLanguageDetection:
    def test_python_detection(self, tmp_py_file):
        assert BaseAgent._get_language(tmp_py_file) == "python"

    def test_javascript_detection(self, tmp_js_file):
        assert BaseAgent._get_language(tmp_js_file) == "javascript"

    def test_config_detection(self, tmp_env_file):
        assert BaseAgent._get_language(tmp_env_file) == "config"

    def test_unknown_detection(self, tmp_md_file):
        assert BaseAgent._get_language(tmp_md_file) == "unknown"

    def test_typescript_detection(self, tmp_path):
        f = tmp_path / "index.tsx"
        f.write_text("export default function App() {}")
        assert BaseAgent._get_language(f) == "javascript"

    def test_yaml_config_detection(self, tmp_path):
        f = tmp_path / "config.yaml"
        f.write_text("key: value")
        assert BaseAgent._get_language(f) == "config"


class TestBaseAgentSaveFindings:
    def test_save_findings_inserts_rows(self, session, mock_provider):
        """Verify _save_findings() inserts correct number of rows."""
        agent = ArchitectAgent(session, mock_provider)
        findings = [
            Finding(
                file_path="/path/to/file.py", line_start=10, line_end=10,
                severity="HIGH", category="Architecture",
                title="Missing index", description="No index on user_id",
                remediation="Add index", confidence=0.85,
            ),
            Finding(
                file_path="/path/to/file.py", line_start=20, line_end=22,
                severity="MEDIUM", category="Architecture",
                title="Blocking I/O", description="sync in async",
                remediation="Use async version", confidence=0.7,
            ),
        ]
        agent._save_findings("/path/to/file.py", findings)

        with session.get_connection() as conn:
            rows = conn.execute("SELECT * FROM findings").fetchall()
        assert len(rows) == 2
        assert rows[0]["severity"] == "HIGH"
        assert rows[0]["title"] == "Missing index"
        assert rows[1]["severity"] == "MEDIUM"


# ── Individual Agent Tests ──────────────────────────────────────────────────

class TestArchitectAgent:
    def test_prompt_contains_owasp_and_security(self, session, mock_provider):
        """ArchitectAgent system prompt references security architecture."""
        agent = ArchitectAgent(session, mock_provider)
        prompt_text = agent._build_system_prompt("python")
        assert "secrets" in prompt_text.lower()
        assert "injection" in prompt_text.lower()

    def test_prompt_contains_scalability(self, session, mock_provider):
        agent = ArchitectAgent(session, mock_provider)
        prompt_text = agent._build_system_prompt("python")
        assert "scalability" in prompt_text.lower() or "n+1" in prompt_text.lower()


class TestDeveloperAgent:
    def test_prompt_contains_solid(self, session, mock_provider):
        """DeveloperAgent system prompt references SOLID principles."""
        agent = DeveloperAgent(session, mock_provider)
        prompt_text = agent._build_system_prompt("python")
        assert "solid" in prompt_text.lower() or "senior developer" in prompt_text.lower()

    def test_prompt_contains_clean_code(self, session, mock_provider):
        agent = DeveloperAgent(session, mock_provider)
        prompt_text = agent._build_system_prompt("python")
        assert "error handling" in prompt_text.lower() or "patterns" in prompt_text.lower()


class TestQaAgent:
    def test_receives_wave1_context(self, session, mock_provider, tmp_py_file):
        """QaAgent.analyze() passes context through to _build_prompt()."""
        context = FindingList(findings=[
            Finding(
                file_path="example.py", line_start=5, line_end=5,
                severity="HIGH",
                title="Risky function", description="No validation",
                remediation="Add validation", confidence=0.9,
            )
        ])
        agent = QaAgent(session, mock_provider)
        # Analyze should not crash and should pass context
        result = agent.analyze(tmp_py_file, context=context)
        assert isinstance(result, FindingList)
        # Provider was called (the prompt was built and invoked)
        mock_provider.invoke_structured.assert_called_once()


class TestDevexpAgent:
    def test_backend_prompt_variant(self, session, mock_provider):
        """DevexpAgent adapts prompt for Python/FastAPI stack."""
        agent = DevexpAgent(session, mock_provider)
        prompt_text = agent._build_system_prompt("python")
        assert "api" in prompt_text.lower() or "ergonomics" in prompt_text.lower()
        assert "status codes" in prompt_text.lower() or "error shapes" in prompt_text.lower()

    def test_frontend_prompt_variant(self, session, mock_provider):
        """DevexpAgent adapts prompt for JavaScript/frontend."""
        agent = DevexpAgent(session, mock_provider)
        prompt_text = agent._build_system_prompt("javascript")
        assert "js/ts" in prompt_text.lower() or "frontend" in prompt_text.lower()


# ── ProductManagerAgent Tests ───────────────────────────────────────────────

class TestProductManagerAgent:
    def test_summarize_writes_module_summary(self, session, mock_provider, tmp_py_file):
        """Mock provider returning valid SummaryOutput. Verify module_summaries populated."""
        mock_provider.invoke_structured.return_value = SummaryOutput(
            purpose="A utility module for greeting users.",
            key_functions=["hello() — returns greeting string"],
        )

        # Pre-populate module_summaries with the file path
        rel_path = tmp_py_file.name
        with session.get_connection() as conn:
            conn.execute(
                "INSERT INTO module_summaries (file_path) VALUES (?)",
                (rel_path,)
            )

        agent = ProductManagerAgent(session, mock_provider, tmp_py_file.parent)
        agent.summarize(tmp_py_file)

        with session.get_connection() as conn:
            row = conn.execute(
                "SELECT purpose, key_functions FROM module_summaries WHERE file_path = ?",
                (rel_path,)
            ).fetchone()
        assert row is not None
        assert "utility module" in row["purpose"]
        assert "hello" in row["key_functions"]

    def test_verify_brd_reads_summaries(self, session, mock_provider, tmp_path):
        """Pre-populate module_summaries. Verify verify_brd() reads and produces results."""
        # Pre-populate summaries
        with session.get_connection() as conn:
            conn.execute(
                "INSERT INTO module_summaries (file_path, purpose, key_functions) VALUES (?, ?, ?)",
                ("app.py", "Main application entry point", json.dumps(["main()"])),
            )

        # Create a BRD file
        brd_file = tmp_path / "requirements.md"
        brd_file.write_text("The system must have a main entry point.")

        # Mock: first call returns RequirementList, subsequent calls return VerificationResult
        from codevigil.core.schemas import RequirementList, Requirement
        mock_provider.invoke_structured.side_effect = [
            RequirementList(requirements=[
                Requirement(id=1, description="Must have entry point", category="Logic")
            ]),
            VerificationResult(
                requirement_id=1, status="MET",
                justification="app.py contains main()",
                evidence_files=["app.py"],
            ),
        ]

        agent = ProductManagerAgent(session, mock_provider, tmp_path)
        agent.verify_brd(brd_file)

        # Verify the requirement was saved
        with session.get_connection() as conn:
            rows = conn.execute("SELECT * FROM brd_requirements").fetchall()
        assert len(rows) == 1
        assert rows[0]["status"] == "MET"


# ── Failure Resilience ──────────────────────────────────────────────────────

class TestAgentFailureResilience:
    def test_all_agents_empty_result_on_provider_failure(self, session, tmp_py_file):
        """Force provider to raise. Verify each agent returns empty FindingList."""
        failing_provider = MagicMock()
        failing_provider.invoke_structured.side_effect = Exception("LLM is down")

        agents = [
            ArchitectAgent(session, failing_provider),
            DeveloperAgent(session, failing_provider),
            QaAgent(session, failing_provider),
            DevexpAgent(session, failing_provider),
        ]

        for agent in agents:
            result = agent.analyze(tmp_py_file)
            assert isinstance(result, FindingList), f"{agent.role_name} didn't return FindingList"
            assert len(result.findings) == 0, f"{agent.role_name} returned findings on failure"
