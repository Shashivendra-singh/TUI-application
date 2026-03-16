from unittest.mock import patch, MagicMock
import pytest
import json
import sqlite3
from pathlib import Path
from codevigil.core.schemas import ScanResult, Finding, BRDRequirement, TriageResult, FindingList
from codevigil.agents.product_manager_agent import SummaryOutput
from codevigil.providers.base import BaseProvider

class FakeProvider(BaseProvider):
    """
    Mock provider that returns predictable findings for testing.
    """
    ENV_VAR = "FAKE_KEY"
    STRUCTURED_OUTPUT = "native"
    NOTE = "Fake provider for testing"

    def __init__(self, model_name="fake-model", api_key="fake"):
        self.api_key = api_key
        self.model_name = model_name
        self.call_count = 0
        self.total_input_tokens = 0
        self.total_output_tokens = 0
        self.cost_per_1m_input = 0.0
        self.cost_per_1m_output = 0.0
        # No super().__init__() because it calls get_llm which we want to mock lightly

    def get_llm(self):
        from unittest.mock import MagicMock
        mock_llm = MagicMock()
        mock_llm.invoke.return_value = MagicMock(content='{"findings": []}')
        return mock_llm

    def complete(self, prompt: str, **kwargs) -> str:
        # Triage mode: return enough to trigger high risk for analysis files
        if "HIGH_RISK" in prompt or "triage" in prompt.lower():
            return "src/auth/login.py: HIGH_RISK\nsrc/api/users.py: HIGH_RISK"
        
        # Review mode (if used instead of invoke_structured)
        findings = [
            {
                "file_path": "src/auth/login.py",
                "line_start": 47, "line_end": 52,
                "severity": "CRITICAL", "agent": "developer",
                "title": "SQL Injection", "description": "desc",
                "remediation": "fix", "confidence": 0.95
            }
        ]
        return json.dumps({"findings": findings})
    
    def invoke_structured(self, prompt, output_schema, **kwargs):
        try:
            self.call_count += 1
            name = str(output_schema)
            if "FindingList" in name:
                return FindingList(findings=[
                    Finding(
                        file_path=kwargs.get("file_path", "src/auth/login.py"),
                        line_start=1, line_end=2,
                        severity="CRITICAL", agent="developer",
                        title="SQL Injection", description="desc",
                        remediation="fix", confidence=0.95
                    )
                ])
            elif "SummaryOutput" in name:
                return SummaryOutput(
                    purpose="Mocked purpose",
                    key_functions=["fn1()"]
                )
            elif "TriageResult" in name:
                input_files = kwargs.get("files", [])
                triage_files = []
                for f in input_files:
                    path = str(f)
                    triage_files.append({"file_path": path, "risk_level": "HIGH", "reason": "test"})
                
                return TriageResult(
                    scanned_path="/tmp",
                    files=triage_files or [{"file_path": "src/auth/login.py", "risk_level": "HIGH", "reason": "test"}],
                    duration_seconds=0.1,
                    total_files=len(triage_files) or 1
                )
            # Default fallback
            return output_schema()
        except Exception as e:
            import traceback
            print(f"FAILED FakeProvider.invoke_structured: {e}")
            traceback.print_exc()
            raise

    def get_token_summary(self) -> dict:
        return {"input_tokens": 100, "output_tokens": 50, "estimated_cost": 0.0, "total_tokens": 150}
    
    def reset(self):
        self.call_count = 0

@pytest.fixture
def fake_provider():
    """Provides a mock LLM provider."""
    return FakeProvider()

@pytest.fixture
def tmp_sandbox(tmp_path):
    """Sets up a realistic fake repo for verification testing."""
    src_dir = tmp_path / "src"
    src_dir.mkdir()
    
    auth_dir = src_dir / "auth"
    auth_dir.mkdir()
    
    login_py = auth_dir / "login.py"
    login_py.write_text(
        "def login():\n"
        "    print('Logging in...')\n"
        "    return True\n\n"
        "def helper1(): return 1\n"
        "def helper2(): return 2\n"
        "def helper3(): return 3\n"
        "def helper4(): return 4\n"
        "def logout():\n"
        "    return False\n"
    )
    
    api_dir = src_dir / "api"
    api_dir.mkdir()
    users_py = src_dir / "api" / "users.py"
    users_py.write_text(
        "import os\n\n"
        "def get_users():\n"
        "    users = []\n"
        "    for i in range(50):\n"
        "        users.append(f'user_{i}')\n"
        "    return users\n\n"
        "def add_user(name):\n"
        "    pass\n"
        "def delete_user(id):\n"
        "    pass\n"
    )
    
    return tmp_path

@pytest.fixture
def fake_scan_result():
    """Returns a complete ScanResult object."""
    findings = [
        Finding(
            file_path="src/auth/login.py",
            line_start=47, line_end=52,
            severity="CRITICAL", agent="developer",
            title="SQL injection via unsanitized input",
            description="User input concatenated into raw SQL",
            remediation="Use parameterized queries",
            confidence=0.95
        ),
        Finding(
            file_path="src/api/users.py",
            line_start=112, line_end=115,
            severity="HIGH", agent="architect",
            title="Missing rate limiting on public endpoint",
            description="No rate limit on /users endpoint",
            remediation="Add rate limiting middleware",
            confidence=0.85
        ),
        Finding(
            file_path="src/auth/login.py",
            line_start=47, line_end=52,
            severity="CRITICAL", agent="qa",
            title="SQL injection has no test coverage",
            description="No test for the vulnerable path",
            remediation="Add test asserting parameterized query",
            confidence=0.90
        )
    ]
    return ScanResult(
        session_id="test-001",
        scanned_path="/tmp/fake-repo",
        duration_seconds=12.4,
        files_analyzed=2,
        findings=findings,
        status="complete",
        exit_code=0
    )

@pytest.fixture
def db_session(tmp_path):
    """Provides a fresh SessionManager pointed at a temp SQLite file."""
    from codevigil.core.session import SessionManager
    db_path = tmp_path / "test_session.db"
    # SessionManager expects a path string
    session = SessionManager(db_path=str(db_path))
    return session

@pytest.fixture(autouse=True)
def mock_provider_factory(fake_provider):
    """Patch ProviderFactory to always return the fake_provider."""
    with patch("codevigil.providers.factory.ProviderFactory.create", return_value=fake_provider):
        yield
