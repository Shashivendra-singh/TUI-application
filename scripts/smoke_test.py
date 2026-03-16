import sys

def run_tests():
    print("Running Smoke Tests...")
    fails = 0
    
    # 1. Imports
    try:
        from codevigil.core import CodeVigilOrchestrator, LeadArbitrator, DeterministicVerifier, SandboxWatchdog
        from codevigil.tui import LocalChatEngine
        from codevigil.tui.intent_router import process_output
        print("✅ Imports: PASS")
    except Exception as e:
        print(f"❌ Imports: FAIL - {e}")
        fails += 1
        return
        
    # 2. Instantiation
    try:
        # Mock env vars for providers to avoid validation errors if any
        import os
        os.environ["GOOGLE_API_KEY"] = "mock"
        os.environ["OPENAI_API_KEY"] = "mock"
        
        engine = LocalChatEngine()
        orch = CodeVigilOrchestrator(target_path=".", provider_name="gemini-3-flash-preview")
        arb = LeadArbitrator()
        verif = DeterministicVerifier()
        dog = SandboxWatchdog()
        print("✅ Instantiation: PASS")
    except Exception as e:
        print(f"❌ Instantiation: FAIL - {e}")
        fails += 1
        
    # 3. intent_router on 10 canonical inputs
    try:
        test_cases = [
            ("scan this repo", "scan ."),
            ("review backend", "scan ./backend"),
            ("scan src with pdf", "scan ./src --format pdf"),
            ("triage top 10 files", "triage . --top 10"),
            ("verify spec.md", "verify spec.md"),
            ("report session.db output out.pdf", "report session.db --output out.pdf"),
            ("show providers", "providers"),
            ("scan api using openai", "scan ./api --provider openai"),
            ("scan . diff from main", "scan . --diff --base main"),
            ("analyze frontend", "scan ./frontend")
        ]
        
        router_fails = 0
        for user_input, expected_cmd in test_cases:
            res = process_output("model garble", user_input)
            if res.get("value") != expected_cmd:
                print(f"  ❌ Router FAIL: '{user_input}' -> '{res.get('value')}', expected '{expected_cmd}'")
                router_fails += 1
                
        if router_fails == 0:
            print("✅ Intent Router: PASS")
        else:
            print("❌ Intent Router: FAIL")
            fails += 1
    except Exception as e:
        print(f"❌ Intent Router: FAIL - {e}")
        fails += 1
        
    if fails > 0:
        print(f"\nSmoke Test FAILED with {fails} errors.")
        sys.exit(1)
    else:
        print("\nSmoke Test PASSED.")
        sys.exit(0)

if __name__ == '__main__':
    run_tests()
