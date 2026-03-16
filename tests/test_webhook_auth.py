import pytest
import hmac
import hashlib
import json
from fastapi.testclient import TestClient

class TestWebhookAuth:
    
    @pytest.fixture
    def client(self, monkeypatch):
        monkeypatch.setenv(
            "GITHUB_WEBHOOK_SECRET", "test-secret-xyz"
        )
        # Avoid circular imports or issues by importing app here
        from codevigil.server.webhook_server import app
        return TestClient(app)
    
    def _make_signature(
        self, secret: str, body: bytes
    ) -> str:
        sig = hmac.new(
            secret.encode(), body, hashlib.sha256
        ).hexdigest()
        return f"sha256={sig}"
    
    def test_valid_signature_accepted(self, client):
        """Valid HMAC signature on PR open is accepted."""
        payload = {
            "action": "opened",
            "pull_request": {
                "number": 42,
                "head": {
                    "ref": "feature/test",
                    "sha": "abc123def456",
                    "repo": {"clone_url": "https://github.com/x/y"}
                }
            },
            "repository": {"full_name": "testorg/testrepo"}
        }
        body = json.dumps(payload).encode()
        sig  = self._make_signature("test-secret-xyz", body)
        
        resp = client.post(
            "/webhook/github",
            content=body,
            headers={
                "Content-Type": "application/json",
                "X-Hub-Signature-256": sig
            }
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] in ("queued", "skipped")
    
    def test_invalid_signature_rejected(self, client):
        """Bad HMAC signature returns 401."""
        payload = {"action": "opened"}
        body = json.dumps(payload).encode()
        
        resp = client.post(
            "/webhook/github",
            content=body,
            headers={
                "Content-Type": "application/json",
                "X-Hub-Signature-256": "sha256=badsignature"
            }
        )
        assert resp.status_code == 401
    
    def test_missing_signature_rejected(self, client):
        """Missing signature header returns 401."""
        payload = {"action": "opened"}
        body = json.dumps(payload).encode()
        
        resp = client.post(
            "/webhook/github",
            content=body,
            headers={"Content-Type": "application/json"}
        )
        assert resp.status_code == 401
    
    def test_irrelevant_action_skipped(self, client):
        """Non-PR actions return 200 with status=skipped."""
        payload = {"action": "labeled"}
        body = json.dumps(payload).encode()
        sig  = self._make_signature("test-secret-xyz", body)
        
        resp = client.post(
            "/webhook/github",
            content=body,
            headers={
                "Content-Type": "application/json",
                "X-Hub-Signature-256": sig
            }
        )
        assert resp.status_code == 200
        assert resp.json()["status"] == "skipped"
    
    def test_no_secret_set_allows_all(self, monkeypatch):
        """When GITHUB_WEBHOOK_SECRET is not set, all requests pass through (open mode)."""
        monkeypatch.delenv(
            "GITHUB_WEBHOOK_SECRET", raising=False
        )
        from codevigil.server.webhook_server import app
        client = TestClient(app)
        
        payload = {
            "action": "opened",
            "pull_request": {
                "number": 1,
                "head": {
                    "ref": "main", "sha": "abc",
                    "repo": {"clone_url": "https://github.com/x/y"}
                }
            },
            "repository": {"full_name": "x/y"}
        }
        body = json.dumps(payload).encode()
        
        resp = client.post(
            "/webhook/github",
            content=body,
            headers={"Content-Type": "application/json"}
        )
        assert resp.status_code == 200
