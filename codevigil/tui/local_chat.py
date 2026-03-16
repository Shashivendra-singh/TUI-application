import os
import threading
from pathlib import Path
from typing import Iterator

from huggingface_hub import hf_hub_download

MODEL_REPO = "bartowski/SmolLM2-135M-Instruct-GGUF"
MODEL_FILE = "SmolLM2-135M-Instruct-Q8_0.gguf"
MODEL_DIR = Path.home() / ".cache" / "codevigil" / "models"

HELP_TEXT = """CodeVigil — Command Reference

SCANNING
  scan .                     Full scan, current directory
  scan ./backend             Scan specific folder  
  scan . --diff              Changed files only (git diff)
  scan . --diff --base main  Diff vs specific branch
  scan . --brd brd.md        Verify against BRD file
  scan . --style strict      strict | balanced | lenient
  scan . --focus security    Focus area filter
  scan . --agents qa         Run specific agent only

ANALYSIS  
  triage .                   Dry-run risk analysis (no LLM)
  triage . --top 10          Show top N risky files
  verify requirements.md     Check BRD traceability

REPORTS
  report session.db          Regenerate from session
  costs                      Token spend dashboard
  providers                  List LLM providers

TIPS
  Review Config button        Style, focus, custom rules
  Model button               Switch LLM provider
  /help                      Show this message"""

class LocalChatEngine:
    """
    Lazy-loading local chat engine powered by llama-cpp-python.
    Runs 100% offline using a GGUF model with high CPU inference optimizations.
    """
    _instance = None
    _lock = threading.Lock()

    def __init__(self):
        self.llm = None
        
    @classmethod
    def get_instance(cls):
        with cls._lock:
            if cls._instance is None:
                cls._instance = LocalChatEngine()
            return cls._instance

    def is_model_present(self) -> bool:
        return (MODEL_DIR / MODEL_FILE).exists()

    def ensure_model(self) -> Path:
        """Download model if not present. Returns local path."""
        MODEL_DIR.mkdir(parents=True, exist_ok=True)
        local_path = MODEL_DIR / MODEL_FILE

        if local_path.exists():
            return local_path

        import sys
        print(f"[CodeVigil] Downloading router model ({MODEL_FILE})...", file=sys.stderr)
        print("[CodeVigil] This is a one-time download (~90MB).", file=sys.stderr)

        downloaded = hf_hub_download(
            repo_id=MODEL_REPO,
            filename=MODEL_FILE,
            local_dir=str(MODEL_DIR),
            local_dir_use_symlinks=False,
        )
        print(f"[CodeVigil] Model ready at {downloaded}", file=sys.stderr)
        return Path(downloaded)

    def load_model(self):
        """Load the model into CPU RAM with aggressive performance flags."""
        if self.llm is not None:
            return

        model_path = self.ensure_model()

        
        from llama_cpp import Llama
        import sys
        
        # Suppress ggml_metal_init stderr noise that corrupts Textual rendering
        old_stderr = sys.stderr
        sys.stderr = open(os.devnull, 'w')
        try:
            self.llm = Llama(
                model_path=str(model_path),
                n_ctx=512,  # small context — router doesn't need more
                n_threads=max(1, (os.cpu_count() or 2) - 1),  # Leave 1 core for OS
                use_mmap=True,
                use_mlock=False,
                verbose=False
            )
        finally:
            sys.stderr.close()
            sys.stderr = old_stderr

    def clear_history(self):
        pass

    def route(self, prompt: str) -> str:
        """Run token streaming inference over the local engine for routing."""
        self.load_model()
        
        assert self.llm is not None

        system_prompt = """You are CodeVigil AI — a command router.

OUTPUT RULES — pick exactly one:

1. COMMAND (for scan/triage/verify/report/providers requests):
COMMAND:
<command>

2. CANNED (for greetings/capability/agent questions):
Copy exact template only.

3. FINDING (for code/security/bug questions):
Finding: <title>
Category: <type>
Severity: <level>
Description: <text>
Remediation: <fix>

Path rules: "backend"→./backend, "frontend"→./frontend, else .
Agent rules: qa, architect, developer, devexp, doc
Options: --diff, --brd <file>, --agents <list>, --format pdf|html"""

        # Build messages with no memory window (strictly pattern-matching routing)
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": prompt},
        ]
        
        response = self.llm.create_chat_completion(
            messages=messages,
            max_tokens=48,
            stream=False,
            temperature=0.0,
            top_p=1.0,
            top_k=1,
            repeat_penalty=1.05,
            frequency_penalty=0.0,
            presence_penalty=0.0,
        )
        
        full_response = response["choices"][0]["message"]["content"].strip()
        
        return full_response

    def handle_message(self, user_input: str) -> dict:
        """Route the user input and process the output using the intent router."""
        # AUDIT T2: Intercept with ResponseGuard before any model loading
        from codevigil.tui.response_guard import ResponseGuard
        guard = ResponseGuard()
        guarded_response = guard.intercept(user_input)
        if guarded_response:
            return {"type": "response", "value": guarded_response, "source": "guard"}

        from .intent_router import process_output
        model_output = self.route(user_input)
        result = process_output(model_output, user_input)

        # Optional: log fallback usage for fine-tuning dataset collection
        if result["source"] == "fallback":
            self._log_fallback(user_input, result["value"])

        return result

    def _log_fallback(self, user_input: str, resolved_command: str):
        """Collect fallback cases for future fine-tuning dataset."""
        import json
        from datetime import datetime
        log_entry = {
            "timestamp": datetime.utcnow().isoformat(),
            "user_input": user_input,
            "resolved": resolved_command
        }
        log_path = Path("codevigil_fallback_log.jsonl")
        with open(log_path, "a") as f:
            f.write(json.dumps(log_entry) + "\n")

    def generate_stream(self, prompt: str) -> Iterator[str]:
        """Backward compatibility for TUI streaming, wrapping the intent router."""
        result = self.handle_message(prompt)
        response = result["value"]
        
        if result["type"] == "command":
            if response == "HELP":
                yield HELP_TEXT
                return
            yield f"COMMAND:\n{response}"
            return
        
        words = response.split(" ")
        for i, word in enumerate(words):
            yield word + (" " if i < len(words) - 1 else "")
