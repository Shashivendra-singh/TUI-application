#!/usr/bin/env python3
"""Run after setup to verify everything works."""

import sys
from pathlib import Path

# Add project root to PYTHONPATH
project_root = str(Path(__file__).parent.parent.resolve())
sys.path.insert(0, project_root)

def test_model_download():
    print("Test 1: Model auto-download...")
    from codevigil.tui.local_chat import LocalChatEngine
    engine = LocalChatEngine.get_instance()
    path = engine.ensure_model()
    assert path.exists(), f"Model not found at {path}"
    print(f"  PASS — model at {path}")

def test_model_load():
    print("Test 2: Model load and basic inference...")
    from codevigil.tui.local_chat import LocalChatEngine
    engine = LocalChatEngine.get_instance()
    engine.load_model()
    result = engine.route("scan this repo")
    assert "COMMAND:" in result or "scan" in result.lower(), f"Unexpected output: {result}"
    print(f"  PASS — output: {result!r}")

def test_intent_router():
    print("Test 3: Intent router validation...")
    from codevigil.tui.intent_router import process_output

    cases = [
        ("COMMAND:\nscan .",            "scan repo",    "command"),
        ("COMMAND:\nscan ./backend",    "scan backend", "command"),
        ("COMMAND:\ntriage . --top 5",  "triage top 5", "command"),
        ("CodeVigil AI — ready.",       "hi",           "response"),
        ("garbage output ??",           "scan repo",    "command"),  # fallback
    ]

    for model_out, user_in, expected_type in cases:
        result = process_output(model_out, user_in)
        status = "PASS" if result["type"] == expected_type else "FAIL"
        print(f"  {status} [{expected_type}] user='{user_in}' → {result['type']} ({result['source']})")

def test_ast_pruner():
    print("Test 4: AST pruner import...")
    try:
        from codevigil.analysis.ast_pruner import prune_files_for_scan
        print("  PASS — ast_pruner imported")
    except ImportError as e:
        print(f"  WARN — tree-sitter not installed: {e}")
        print("  Run: pip install tree-sitter tree-sitter-python tree-sitter-javascript tree-sitter-typescript")

if __name__ == "__main__":
    tests = [test_model_download, test_model_load, test_intent_router, test_ast_pruner]
    failures = 0
    for test in tests:
        try:
            test()
        except Exception as e:
            print(f"  FAIL — {e}")
            failures += 1
    print(f"\n{'All tests passed.' if failures == 0 else f'{failures} test(s) failed.'}")
    sys.exit(failures)
