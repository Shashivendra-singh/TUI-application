import sqlite3
import os
from pathlib import Path
from datetime import datetime, timedelta
from typing import Dict, Any

COSTS = {
    # Resolved model names
    "gpt-5.2":     {"input": 1.75,  "output": 14.00},
    "gpt-5.2-pro": {"input": 21.00, "output": 168.00},
    "gpt-5":       {"input": 1.25,  "output": 10.00},
    "gpt-5-mini":  {"input": 0.25,   "output": 2.00},
    "gpt-5-nano":  {"input": 0.05,   "output": 0.40},
    "gpt-4.1":     {"input": 2.00,   "output": 8.00},
    "claude-opus-4-6":   {"input": 5.00, "output": 25.00},
    "claude-sonnet-4-6": {"input": 3.00, "output": 15.00},
    "claude-haiku-4-5":  {"input": 1.00,  "output": 5.00},
    "gemini-3.1-pro-preview":        {"input": 2.00,  "output": 12.00},
    "gemini-3-flash-preview":         {"input": 0.50,   "output": 3.00},
    "gemini-3.1-flash-lite-preview":  {"input": 0.10,   "output": 0.40},
    "gemini-2.5-pro":                 {"input": 1.25,  "output": 10.00},
}

class CostMonitor:
    """
    PHASE D: SQLite-backed cost tracking for the dashboard.
    """
    def __init__(self, db_path: str = None):
        if not db_path:
            db_path = str(Path.home() / ".codevigil" / "cost_tracking.sqlite")
        
        self.db_path = db_path
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        self._init_db()

    def _init_db(self):
        with sqlite3.connect(self.db_path, check_same_thread=False) as conn:

            conn.execute("""
                CREATE TABLE IF NOT EXISTS usage_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT,
                    agent_name TEXT,
                    model TEXT,
                    input_tokens INTEGER,
                    output_tokens INTEGER,
                    cached_tokens INTEGER,
                    cost_usd REAL,
                    was_cache_hit INTEGER,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            """)

    def record_call(self, session_id: str, agent_name: str, model: str, 
                    input_tokens: int, output_tokens: int, cached_tokens: int = 0) -> float:
        """
        Record an LLM call and return the computed cost in USD.
        """
        # AUDIT D1: cost formula
        # cost = (input_tokens/1M × input_price) + (output_tokens/1M × output_price) - (cached_tokens/1M × input_price × 0.90)
        prices = COSTS.get(model, COSTS["gemini-3.1-flash-lite-preview"])
        
        # cost = (input_tokens/1M × input_price) + (output_tokens/1M × output_price) - (cached_tokens/1M × input_price × 0.90)
        input_cost = (input_tokens / 1_000_000) * prices["input"]
        output_cost = (output_tokens / 1_000_000) * prices["output"]
        cache_discount = (cached_tokens / 1_000_000) * prices["input"] * 0.90
        
        total_cost = max(0.0, input_cost + output_cost - cache_discount)
        was_cache_hit = 1 if cached_tokens > 0 else 0

        try:
            with sqlite3.connect(self.db_path, check_same_thread=False) as conn:
                conn.execute("""
                    INSERT INTO usage_logs 
                    (session_id, agent_name, model, input_tokens, output_tokens, cached_tokens, cost_usd, was_cache_hit)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """, (session_id, agent_name, model, input_tokens, output_tokens, cached_tokens, total_cost, was_cache_hit))
        except Exception:
            pass # Audit requirement: record_call must not crash the app

            
        return total_cost

    def get_daily_report(self, days: int = 30) -> Dict[str, Any]:
        """
        AUDIT D1: Returns complete report with all required keys.
        """
        since = (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d %H:%M:%S")
        
        with sqlite3.connect(self.db_path, check_same_thread=False) as conn:

            conn.row_factory = sqlite3.Row
            
            # Totals
            totals = conn.execute("""
                SELECT COUNT(DISTINCT session_id) as total_scans,
                       SUM(cost_usd) as total_cost,
                       AVG(cost_usd) as avg_cost,
                       SUM(was_cache_hit) as cache_hits,
                       COUNT(id) as total_calls,
                       SUM(cached_tokens) as total_cached
                FROM usage_logs WHERE timestamp > ?
            """, (since,)).fetchone()

            # Breakdown by model
            by_model = conn.execute("""
                SELECT model, SUM(cost_usd) as cost, COUNT(id) as calls
                FROM usage_logs WHERE timestamp > ? GROUP BY model
            """, (since,)).fetchall()

            # Breakdown by agent
            by_agent = conn.execute("""
                SELECT agent_name, SUM(cost_usd) as cost, COUNT(id) as calls
                FROM usage_logs WHERE timestamp > ? GROUP BY agent_name
            """, (since,)).fetchall()

            # Top expensive sessions
            top_sessions = conn.execute("""
                SELECT session_id, SUM(cost_usd) as cost
                FROM usage_logs WHERE timestamp > ? GROUP BY session_id
                ORDER BY cost DESC LIMIT 5
            """, (since,)).fetchall()

        total_cost = totals["total_cost"] or 0.0
        total_calls = totals["total_calls"] or 0
        cache_hits = totals["cache_hits"] or 0
        
        report = {
            "total_scans": totals["total_scans"] or 0,
            "total_cost_usd": total_cost,
            "avg_cost_per_scan": totals["avg_cost"] or 0.0,
            "cache_hit_rate": (cache_hits / total_calls) if total_calls > 0 else 0.0,
            "cache_savings_usd": (totals["total_cached"] or 0) / 1_000_000 * 3.0 * 0.9, # Heuristic
            "by_model": {row["model"]: {"cost": row["cost"], "calls": row["calls"]} for row in by_model},
            "by_agent": {row["agent_name"]: {"cost": row["cost"], "calls": row["calls"]} for row in by_agent},
            "top_expensive_sessions": [{"id": r["session_id"], "cost": r["cost"]} for r in top_sessions],
            "recommendations": self._generate_recommendations(by_agent, total_cost)
        }
        return report

    def get_session_cost(self, session_id: str) -> float:
        """Return total cost for a specific session."""
        with sqlite3.connect(self.db_path, check_same_thread=False) as conn:
            row = conn.execute(
                "SELECT SUM(cost_usd) as total FROM usage_logs WHERE session_id = ?",
                (session_id,)
            ).fetchone()
            return row[0] if row and row[0] else 0.0

    def _generate_recommendations(self, by_agent, total_cost) -> list:
        recs = []
        for row in by_agent:
            if row["cost"] > 0.05:
                recs.append(f"Agent '{row['agent_name']}' is responsible for ${row['cost']:.2f}. "
                            f"Consider switching to Gemini-Flash or GPT-4o-mini.")
        
        if not recs and total_cost > 0:
            recs.append("Costs are looking good. Keep up the prompt compression!")
        return recs
