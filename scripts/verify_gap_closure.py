import asyncio
import os
import sys
import time
from pathlib import Path
from codevigil.core.schemas import Finding

from codevigil.core.arbitrator import LeadArbitrator
from codevigil.core.verifier import DeterministicVerifier
from codevigil.core.circuit_breaker import LLMCircuitBreaker, CircuitBreakerError
from codevigil.core.watchdog import SandboxWatchdog

def test_arbitrator():
    print("--- Testing LeadArbitrator ---")
    
    # 3 mock findings on same file and line
    findings = [
        Finding(
            file_path="main.py", line_start=10, line_end=10,
            severity="HIGH", agent="Dev", title="Title1",
            description="Fix memory leak", remediation="Use pool.close() and pool.join()"
        ),
        Finding(
            file_path="main.py", line_start=10, line_end=10,
            severity="CRITICAL", agent="QA", title="Title2",
            description="Memory leak in pool", remediation="Use pool.close() completely"
        ),
        Finding(
            file_path="main.py", line_start=10, line_end=10,
            severity="LOW", agent="Arch", title="Title3",
            description="Avoid pool", remediation="Rewrite using asyncio because it is much better"
        ),
        # Unrelated finding
        Finding(
            file_path="utils.py", line_start=1, line_end=5,
            severity="INFO", agent="Dev", title="Title4",
            description="Add comment", remediation="add # info"
        )
    ]
    
    arb = LeadArbitrator()
    consolidated = arb.arbitrate(findings)
    assert len(consolidated) == 2, f"Expected 2 findings, got {len(consolidated)}"
    
    main_py_finding = [f for f in consolidated if f.file_path == "main.py"][0]
    assert main_py_finding.severity == "CRITICAL", "Highest severity should win"
    assert main_py_finding.is_consolidated == True
    assert getattr(main_py_finding, "contested", False) == True, "Should detect conflict based on rewriting"
    
    print("LeadArbitrator tests passed!")


def test_verifier():
    print("--- Testing DeterministicVerifier ---")
    
    sandbox_dir = Path("/tmp/cv_test_sandbox")
    sandbox_dir.mkdir(exist_ok=True, parents=True)
    
    # Create mock file with 5 lines
    mock_file = sandbox_dir / "test.py"
    mock_file.write_text("line1\nline2\n\nline4\nline5\n")
    
    findings = [
        # Valid
        Finding(file_path="test.py", line_start=1, line_end=2, severity="INFO", agent="a", title="t", description="desc", remediation="rem"),
        Finding(file_path="test.py", line_start=4, line_end=5, severity="INFO", agent="a", title="t", description="desc", remediation="rem"),
        Finding(file_path="test.py", line_start=2, line_end=2, severity="INFO", agent="a", title="t", description="desc", remediation="rem"),
        
        # Invalid: bad file
        Finding(file_path="bad.py", line_start=1, line_end=1, severity="INFO", agent="a", title="t", description="desc", remediation="rem"),
        
        # Invalid: bad line range (out of bounds)
        Finding(file_path="test.py", line_start=10, line_end=11, severity="INFO", agent="a", title="t", description="desc", remediation="rem"),
        
        # Invalid: empty line
        Finding(file_path="test.py", line_start=3, line_end=3, severity="INFO", agent="a", title="t", description="desc", remediation="rem"),
    ]
    
    verifier = DeterministicVerifier()
    valid, filtered = verifier.verify(findings, str(sandbox_dir))
    
    assert len(valid) == 3, f"Expected 3 valid findings, got {len(valid)}"
    assert len(filtered) == 3, f"Expected 3 filtered findings, got {len(filtered)}"
    
    json_log = Path("hallucinations_filtered.json")
    assert json_log.exists(), "hallucinations_filtered.json should be created"
    
    # Cleanup
    mock_file.unlink()
    sandbox_dir.rmdir()
    
    print("DeterministicVerifier tests passed!")


async def test_circuit_breaker():
    print("--- Testing LLMCircuitBreaker ---")
    
    attempts = 0
    
    async def dummy_provider_call():
        nonlocal attempts
        attempts += 1
        if attempts < 3:
            class DummyError(Exception):
                status_code = 429
            raise DummyError("Rate limited")
        return "Success!"
        
    async with LLMCircuitBreaker() as cb:
        # Tweak backoff for test speed
        cb.backoff_factors = [0.1, 0.1, 0.1]
        result = await cb.call(dummy_provider_call)
        assert result == "Success!"
        assert attempts == 3
        
    # Test failure
    async def fail_call():
        class DummyError(Exception):
            status_code = 500
        raise DummyError("Server dead")
        
    try:
        async with LLMCircuitBreaker() as cb:
            cb.backoff_factors = [0.1, 0.1, 0.1, 0.1]
            cb.max_retries = 2
            await cb.call(fail_call)
        assert False, "Should have raised CircuitBreakerError"
    except CircuitBreakerError as e:
        assert e.exit_code == 3
        
    print("LLMCircuitBreaker tests passed!")


def test_watchdog():
    print("--- Testing SandboxWatchdog ---")
    
    wd = SandboxWatchdog()
    sandbox_dir = "/tmp/cv_wd_test_sandbox"
    
    handle = wd.start(sandbox_dir, timeout=10)
    
    time.sleep(2)
    assert handle.poll() is None, "Watchdog process should still be running"
    
    wd.disarm(handle)
    assert handle.poll() is not None, "Watchdog process should be terminated"
    
    print("SandboxWatchdog tests passed!")


async def main():
    test_arbitrator()
    test_verifier()
    await test_circuit_breaker()
    test_watchdog()
    print("\n✅ All Gap Closure Integration Tests Passed!")

if __name__ == "__main__":
    asyncio.run(main())
