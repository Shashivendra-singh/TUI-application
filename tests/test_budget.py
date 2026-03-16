import pytest
import sys

class TestBudgetEnforcement:
    
    @pytest.mark.asyncio
    async def test_scan_halts_when_cost_exceeded(
        self, tmp_sandbox, fake_provider, db_session,
        monkeypatch
    ):
        """
        When CostMonitor reports session cost > max_cost,
        orchestrator must halt and exit with code 4.
        """
        from codevigil.core import cost_monitor as cm_module
        
        # Make CostMonitor always report over budget
        class AlwaysOverBudget:
            def record_call(self, *args, **kwargs):
                return 999.99  # Always over any limit
            def get_session_cost(self, session_id):
                return 999.99  # Way over any max_cost
            def get_daily_report(self, days=7):
                return {"total_cost_usd": 999.99}
        
        # We need to monkeypatch the CostMonitor in the orchestrator module
        monkeypatch.setattr(cm_module, "CostMonitor", lambda: AlwaysOverBudget())
        
        from codevigil.core.orchestrator import CodeVigilOrchestrator
        
        # Mocking Tier 1 triage to exceed budget
        # orch.run_scan checks cost in _phase_triage (phase 2.5) if estimated_cost > max_cost
        # But record_call is what actually keeps track.
        
        orch = CodeVigilOrchestrator(
            target_path=str(tmp_sandbox),
            provider_name="gemini-3-flash-preview"
        )
        orch.provider = fake_provider
        orch.session = db_session
        orch.max_cost = 0.01 # Low limit
        
        # We need to mock _estimate_tier2_cost to return something high
        monkeypatch.setattr(orch, "_estimate_tier2_cost", lambda *args: 100.0)
        
        # Set non-interactive to force SystemExit(4)
        monkeypatch.setattr('sys.stdin.isatty', lambda: False)
        
        with pytest.raises(SystemExit) as exc_info:
            await orch.run_scan()
        
        assert exc_info.value.code == 4

    @pytest.mark.asyncio
    async def test_scan_continues_under_budget(
        self, tmp_sandbox, fake_provider, db_session
    ):
        """Normal scan under budget completes successfully."""
        from codevigil.core.orchestrator import CodeVigilOrchestrator
        from codevigil.core.schemas import ScanResult
        
        orch = CodeVigilOrchestrator(
            target_path=str(tmp_sandbox),
            provider_name="gemini-3-flash-preview"
        )
        orch.provider = fake_provider
        orch.session = db_session
        orch.max_cost = 100.0
        
        result = await orch.run_scan()
        
        assert isinstance(result, ScanResult)
        assert result.exit_code == 0
