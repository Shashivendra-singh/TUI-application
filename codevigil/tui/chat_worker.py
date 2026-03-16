#!/usr/bin/env python3
"""
Standalone chat worker — runs the SmolLM2 model and prints tokens to stdout.
Called as a subprocess by the TUI. This avoids ALL threading/event-loop issues.

Usage: python chat_worker.py "user prompt here"
Output: tokens printed to stdout as they are generated, flushed immediately.
        First line is always "MODEL_READY" to signal the model is loaded.
        Last line is always "DONE" to signal generation is complete.
        Enriched with AST context and SHA256 caching.
"""
import sys
import os
from pathlib import Path

def main():
    if len(sys.argv) < 2:
        print("ERROR: No prompt provided", flush=True)
        sys.exit(1)

    prompt = sys.argv[1]
    repo_root = str(Path(__file__).resolve().parent.parent.parent)

    # 1. Check Cache first
    from codevigil.analysis.cache import ResultCache
    cache = ResultCache(repo_root)
    cached_result = cache.get(prompt)
    if cached_result:
        print("MODEL_READY", flush=True)
        sys.stdout.write(cached_result)
        sys.stdout.flush()
        print("\nDONE", flush=True)
        return

    # 2. Enrich with Context if it looks like a code question
    context = ""
    keywords = ["review", "security", "vuln", "vulnerability", "auth", "login", "sql", "xss", "code", "function"]
    if any(kw in prompt.lower() for kw in keywords):
        try:
            from codevigil.analysis.context_builder import ContextBuilder
            builder = ContextBuilder(repo_root)
            # Try to build review context based on the prompt
            context = builder.build_review_context(prompt)
        except Exception:
            pass

    # 3. Load Model and Generate
    # Suppress ALL stderr (ggml_metal_init noise)
    stderr_fd = os.dup(2)
    devnull = os.open(os.devnull, os.O_WRONLY)
    os.dup2(devnull, 2)

    try:
        from codevigil.tui.local_chat import LocalChatEngine
        engine = LocalChatEngine.get_instance()
        engine.load_model()
    finally:
        # Restore stderr
        os.dup2(stderr_fd, 2)
        os.close(devnull)
        os.close(stderr_fd)

    print("MODEL_READY", flush=True)

    # Combine prompt with context if found
    full_user_prompt = prompt
    if context and "No relevant functions found" not in context:
        full_user_prompt = f"CONTEXT:\n{context}\n\nUSER QUESTION:\n{prompt}"

    accumulated = ""
    for token in engine.generate_stream(full_user_prompt):
        sys.stdout.write(token)
        sys.stdout.flush()
        accumulated += token

    # 4. Save to Cache
    try:
        if accumulated.strip():
            cache.set(prompt, accumulated)
    except Exception:
        pass

    print("\nDONE", flush=True)


if __name__ == "__main__":
    main()
