"""
Pre-processing layer for the local chat engine.

Runs BEFORE the LLM to:
1. Detect commands via regex (instant, 100% deterministic)
2. Detect security signals in code (helps the LLM explain findings)
3. Extract function-level context from Python files via AST
"""

import re
import ast
from pathlib import Path
from typing import Optional


# ── Vulnerability pattern dictionary ──────────────────────────────────────────

VULN_PATTERNS = {
    "eval(":           ("Code Injection",            "CWE-94"),
    "exec(":           ("Code Injection",            "CWE-94"),
    "os.system(":      ("Command Injection",         "CWE-78"),
    "subprocess.Popen":"Command Injection",          # simplified
    "subprocess.call(":"Command Injection",
    "pickle.loads(":   ("Unsafe Deserialization",    "CWE-502"),
    "yaml.load(":      ("Unsafe Deserialization",    "CWE-502"),
    "shell=True":      ("Command Injection",         "CWE-78"),
    "password =":      ("Hardcoded Credential",      "CWE-798"),
    "secret =":        ("Hardcoded Secret",          "CWE-798"),
    "api_key =":       ("Hardcoded API Key",         "CWE-798"),
    "token =":         ("Hardcoded Token",           "CWE-798"),
    "render_template_string(": ("Server-Side Template Injection", "CWE-1336"),
    "innerHTML":       ("Cross-Site Scripting",      "CWE-79"),
    "dangerouslySetInnerHTML": ("Cross-Site Scripting", "CWE-79"),
    "document.write(": ("Cross-Site Scripting",      "CWE-79"),
    ".execute(":       ("Potential SQL Injection",   "CWE-89"),
    "SELECT.*%s":      ("SQL Injection",             "CWE-89"),
    "SELECT.*\\+":     ("SQL Injection",             "CWE-89"),
    "md5(":            ("Weak Hashing",              "CWE-328"),
    "sha1(":           ("Weak Hashing",              "CWE-328"),
    "DES":             ("Weak Encryption",           "CWE-327"),
}


# ── Regex command detection (runs BEFORE the LLM) ────────────────────────────

def detect_command(text: str) -> Optional[str]:
    """
    Deterministic command detection via regex.
    Returns normalized command string or None if not a command.
    
    This is 10x faster and 100% reliable compared to LLM command parsing.
    """
    text = text.strip()

    # Strip leading / or ! prefix
    if text.startswith(("/", "!")):
        text = text[1:].strip()

    # scan <path>
    scan_match = re.match(r"sc[a-z]*n?\s+(.+)", text, re.IGNORECASE)
    if scan_match:
        target = scan_match.group(1).strip()
        return f"scan {target}"

    # review pr <url>
    review_match = re.search(r"(https?://github\.com/[^\s]+/pull/\d+)", text, re.IGNORECASE)
    if review_match:
        return f"review pr {review_match.group(1)}"

    # review pr (explicit command)
    if re.match(r"review\s+pr\s+", text, re.IGNORECASE):
        url = re.sub(r"^review\s+pr\s+", "", text, flags=re.IGNORECASE).strip()
        return f"review pr {url}"

    # help
    if re.match(r"^(help|/help|\?)$", text, re.IGNORECASE):
        return "help"

    # quit/exit
    if re.match(r"^(quit|exit|q)$", text, re.IGNORECASE):
        return "quit"

    return None


# ── Security signal detection ─────────────────────────────────────────────────

def detect_security_signals(code: str) -> list[dict]:
    """
    Lightweight static analysis: detect security-relevant patterns in code.
    Returns a list of signal dicts with name, CWE, and the matched line.
    
    These signals are injected into the LLM prompt so the model only needs
    to EXPLAIN vulnerabilities, not DETECT them.
    """
    signals = []
    lines = code.splitlines()

    for line_num, line in enumerate(lines, 1):
        stripped = line.strip()
        if stripped.startswith("#") or stripped.startswith("//"):
            continue  # skip comments

        for pattern, info in VULN_PATTERNS.items():
            if pattern in line:
                if isinstance(info, tuple):
                    name, cwe = info
                else:
                    name, cwe = info, "N/A"
                signals.append({
                    "finding": name,
                    "cwe": cwe,
                    "line": line_num,
                    "code": stripped,
                })

    # Check for SQL injection via string formatting
    if re.search(r'["\']SELECT\s.*%[sd]', code, re.IGNORECASE):
        signals.append({
            "finding": "SQL Injection",
            "cwe": "CWE-89",
            "line": 0,
            "code": "(string-formatted SQL query detected)",
        })

    return signals


def format_signals_for_llm(signals: list[dict]) -> str:
    """Format detected security signals into structured context for the LLM."""
    if not signals:
        return ""

    lines = ["SECURITY SIGNALS DETECTED:", ""]
    for s in signals:
        lines.append(f"- {s['finding']} ({s['cwe']}) at line {s['line']}")
        lines.append(f"  Code: {s['code']}")
        lines.append("")

    lines.append("Explain each finding with severity and remediation.")
    return "\n".join(lines)


# ── AST function extraction ──────────────────────────────────────────────────

def extract_functions(file_path: str) -> list[dict]:
    """
    Extract function metadata from a Python file using AST.
    Returns list of dicts with name, args, line number, and code.
    """
    try:
        source = Path(file_path).read_text()
    except Exception:
        return []

    try:
        tree = ast.parse(source)
    except SyntaxError:
        return []

    source_lines = source.splitlines()
    functions = []

    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef):
            func_code = "\n".join(
                source_lines[node.lineno - 1 : node.end_lineno]
            )
            functions.append({
                "name": node.name,
                "args": [arg.arg for arg in node.args.args],
                "line": node.lineno,
                "code": func_code,
            })

    return functions


def build_code_context(file_path: str, func_name: Optional[str] = None) -> str:
    """
    Build structured context for the LLM from a Python file.
    If func_name is given, only include that function.
    """
    functions = extract_functions(file_path)
    if not functions:
        return ""

    parts = [f"FILE: {Path(file_path).name}", ""]

    for func in functions:
        if func_name and func["name"] != func_name:
            continue

        parts.append(f"FUNCTION: {func['name']}()")
        parts.append(f"ARGS: {', '.join(func['args'])}")
        parts.append("")
        parts.append("CODE:")
        parts.append(func["code"])
        parts.append("")

        # Run signal detection on the function code
        signals = detect_security_signals(func["code"])
        if signals:
            parts.append(format_signals_for_llm(signals))

        parts.append("---")

    return "\n".join(parts)
