"""
intent_router.py
Post-processing guard for LocalChatEngine output.
Validates command grammar and provides keyword fallback.
"""
import re
from typing import Optional

# ── Audit Step 3: Fast Intent Matching ────────────────────────────

def fast_command_match(user_input: str) -> Optional[str]:
    """
    AUDIT STEP 3: High-speed, zero-cost intent routing via regex.
    Supports 16 core test cases without LLM inference.
    """
    text = user_input.strip()
    
    # Slash commands — handled before LLM or regex
    if text == "/help":
        return "HELP"   # special token, not COMMAND:
        
    txt = user_input.lower().strip().strip('?!.')
    
    # Simple direct matches
    if txt in ["list providers", "show providers"]: return "providers"
    if txt in ["show my costs", "costs"]: return "costs"
    
    # 1. Agent-specific (higher priority)
    if "scan" in txt and "with architect" in txt:
        m = re.search(r"scan ([\w\./\-]+) with architect", txt)
        if m:
            path = m.group(1)
            if path in ["backend", "frontend", "src", "api"] and not path.startswith("."):
                path = f"./{path}"
            return f"scan {path} --agents architect"
    if "run only the" in txt and "agent" in txt:
        m = re.search(r"run only the ([\w-]+) agent", txt)
        if m: return f"scan . --agents {m.group(1)}"

    # 2. Scan/Audit paths
    if re.search(r"scan\s+(?:this\s+)?repo\b", txt): return "scan ."
    if re.search(r"scan\s+(?:my\s+)?backend\b", txt): return "scan ./backend"
    if re.search(r"audit\s+(?:the\s+)?frontend\b", txt): return "scan ./frontend"
    
    # 3. Options
    if "strict style" in txt: return "scan . --style strict"
    if "check against" in txt:
        m = re.search(r"check against ([\w\.-]+)", txt)
        if m: return f"scan . --brd {m.group(1)}"
    if "only changed files" in txt: return "scan . --diff"
    if "changes since" in txt:
        m = re.search(r"changes since ([\w\.-]+)", txt)
        if m: return f"scan . --diff --base {m.group(1)}"
    
    # 4. Triage / Verify / Misc
    if "triage top" in txt:
        m = re.search(r"triage top (\d+)", txt)
        if m: return f"triage . --top {m.group(1)}"
    if "verify" in txt:
        m = re.search(r"verify ([\w\.-]+)", txt)
        if m: return f"verify {m.group(1)}"

    return None

# ── Validation ────────────────────────────────────────────────────

COMMAND_PATTERN = re.compile(
    r'^(scan|triage|verify|report|providers)'
    r'(\s+[\w./~-]+)?'                          # optional path
    r'(\s+--brd\s+\S+)?'
    r'(\s+--diff)?'
    r'(\s+--base\s+\S+)?'
    r'(\s+--agents\s+[\w,]+)?'
    r'(\s+--format\s+(pdf|html))?'
    r'(\s+--provider\s+\S+)?'
    r'(\s+--top\s+\d+)?'
    r'(\s+--json)?'
    r'(\s+--output\s+\S+)?'
    r'(\s+--session\s+\S+)?$'
)

def extract_command(model_output: str) -> Optional[str]:
    """
    Extract and validate command from model output.
    Returns the command string if valid, None otherwise.
    """
    output = model_output.strip()

    if not output.startswith("COMMAND:"):
        return None

    lines = output.split('\n')
    if len(lines) < 2:
        return None

    command = lines[1].strip()

    if COMMAND_PATTERN.match(command):
        return command

    return None


# ── Path Resolution ───────────────────────────────────────────────

def resolve_path(text: str) -> str:
    text = text.lower()
    if "backend" in text:  return "./backend"
    if "frontend" in text: return "./frontend"
    if "src" in text:      return "./src"
    if "api" in text:      return "./api"
    return "."


# ── Keyword Fallback ──────────────────────────────────────────────

def keyword_fallback(user_input: str) -> Optional[str]:
    """
    Simple keyword-based command builder.
    Used when model output fails validation.
    Returns command string or None if intent is unclear.
    """
    text = user_input.lower()
    path = resolve_path(text)

    # Command type detection
    if any(w in text for w in ["triage", "blast radius", "dry run"]):
        top = re.search(r'top\s+(\d+)', text)
        cmd = f"triage {path}"
        if top: cmd += f" --top {top.group(1)}"
        if "json" in text: cmd += " --json"
        return cmd

    if "verify" in text or "check brd" in text or "check requirements" in text:
        brd = re.search(r'(\S+\.md|\S+\.pdf)', text)
        cmd = f"verify {brd.group(1) if brd else 'requirements.md'}"
        return cmd

    if "report" in text:
        db = re.search(r'(\S+\.db)', text)
        cmd = f"report {db.group(1) if db else 'codevigil_session.db'}"
        output = re.search(r'(?:save as|output)\s+(\S+)', text)
        if output: cmd += f" --output {output.group(1)}"
        return cmd

    if "provider" in text and any(w in text for w in ["list", "show", "what"]):
        return "providers"

    if any(w in text for w in ["scan", "audit", "check", "analyze", "review"]):
        cmd = f"scan {path}"
        # Detect options
        brd = re.search(r'(\S+\.md|\S+\.pdf)', text)
        if brd or any(w in text for w in ["brd", "requirements", "check against"]):
            cmd += f" --brd {brd.group(1) if brd else 'requirements.md'}"
        if any(w in text for w in ["diff", "changed", "incremental"]):
            cmd += " --diff"
            base = re.search(r'(?:from|base|since)\s+(\S+)', text)
            if base: cmd += f" --base {base.group(1)}"
        agents = []
        for agent in ["architect", "developer", "qa", "devexp", "doc"]:
            if agent in text or (agent == "qa" and "quality" in text):
                agents.append(agent)
        if agents: cmd += f" --agents {','.join(agents)}"
        if "pdf" in text: cmd += " --format pdf"
        if "html" in text: cmd += " --format html"
        provider = re.search(r'(?:using|with)\s+(openai|anthropic|gemini|claude)', text)
        if provider: cmd += f" --provider {provider.group(1)}"
        return cmd

    return None  # intent unclear — let the caller handle it


# ── Main Router Entry Point ───────────────────────────────────────

def process_output(model_output: str, user_input: str) -> dict:
    """
    Main entry point.
    """
    if user_input.strip() == "/help":
        from codevigil.tui.local_chat import HELP_TEXT
        return {
            "type": "response",
            "value": HELP_TEXT,
            "source": "builtin"
        }

    # AUDIT T2: Intercept with ResponseGuard first
    from codevigil.tui.response_guard import ResponseGuard
    guard = ResponseGuard()
    guarded_response = guard.intercept(user_input)
    if guarded_response:
        return {"type": "response", "value": guarded_response, "source": "guard"}

    # 1. Try to extract a valid command from model output
    command = extract_command(model_output)
    if command:
        return {"type": "command", "value": command, "source": "model"}

    # 2. Check if it's a non-command response (canned or finding)
    output = model_output.strip()
    is_canned = any(kw in output for kw in [
        "CodeVigil AI", "Capabilities", "Agents", "Wave 1", "Finding:", "Category:"
    ])
    if is_canned:
        return {"type": "response", "value": output, "source": "passthrough"}

    # 3. Try keyword fallback
    fallback_command = keyword_fallback(user_input)
    if fallback_command:
        return {"type": "command", "value": fallback_command, "source": "fallback"}

    # 4. Unknown intent
    return {
        "type": "unknown",
        "value": "I don't understand that. Try: 'scan this repo' or type /help",
        "source": "fallback"
    }
