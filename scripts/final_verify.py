import sys
import os
from pathlib import Path
import re

# Add project root to sys.path
project_root = str(Path(__file__).resolve().parent.parent)
sys.path.insert(0, project_root)

import tiktoken

def verify_phase_a():
    print("--- Phase A: Prompt Compression Audit ---")
    filenames = [
        'codevigil/agents/architect_agent.py',
        'codevigil/agents/developer_agent.py',
        'codevigil/agents/qa_agent.py',
        'codevigil/agents/devexp_agent.py',
        'codevigil/agents/product_manager_agent.py'
    ]
    enc = tiktoken.get_encoding('cl100k_base')
    for fname in filenames:
        if not os.path.exists(fname): continue
        with open(fname, 'r') as f:
            content = f.read()
            # Match uppercase SYSTEM_PROMPT =
            match = re.search(r'SYSTEM_PROMPT\s*=\s*(?:f?\"\"\"(.*?)\"\"\"|f?\'\'\'(.*?)\'\'\')', content, re.DOTALL)
            if match:
                prompt = match.group(1) or match.group(2)
                tokens = len(enc.encode(prompt))
                status = "✅ PASS" if tokens < 200 else "⚠️ WARNING"
                print(f"{fname:40} | {tokens:3} tokens | {status}")

def verify_tui_guard():
    print("\n--- TUI: ResponseGuard Audit ---")
    try:
        from codevigil.tui.response_guard import ResponseGuard
        guard = ResponseGuard()
        test_queries = [
            "What can you do?",
            "Which agents are available?",
            "list commands",
            "hello"
        ]
        for q in test_queries:
            res = guard.intercept(q)
            if res:
                print(f"Query: '{q}' -> ✅ INTERCEPTED")
            else:
                print(f"Query: '{q}' -> ❌ MISSED")
    except Exception as e:
        print(f"Guard verification failed: {e}")

if __name__ == "__main__":
    verify_phase_a()
    verify_tui_guard()
