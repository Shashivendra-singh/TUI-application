"""
tui/response_guard.py — Deterministic response interceptor for the CodeVigil TUI.

Runs BEFORE the local LLM. Catches known question patterns and returns
hardcoded, accurate responses — eliminating hallucination for predictable
question categories entirely.

A 135M model cannot reliably recall structured information under varied
phrasings. This guard handles it deterministically so the model only
needs to handle what it is actually good at: command routing.

Usage in your chat handler:
    from codevigil.tui.response_guard import GuardedResponse, intercept

    guarded = intercept(user_message)
    if guarded:
        # Return guarded.text directly — do NOT call the LLM
        display(guarded.text)
    else:
        # Fall through to LLM inference as normal
        run_llm(user_message)
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Optional


# ── Response templates ────────────────────────────────────────────────────────
# These are the exact strings returned for each category.
# Edit here to update what the assistant says — never rely on the model
# to reproduce this information accurately.

_CAPABILITIES_RESPONSE = """\
CodeVigil AI — Capabilities

I can do three things:

1) Run CodeVigil operations
   Say what you want in plain English and I will convert it to the correct command.

   Examples:
     "scan this repo"                     → scan .
     "scan backend with qa agent as pdf"  → scan ./backend --agents qa --format pdf
     "triage project, show top 10 files"  → triage . --top 10
     "verify brd.md against last scan"    → verify brd.md --session <db>
     "regenerate report from scan.db"     → report scan.db
     "list providers"                     → providers

2) Answer code and architecture questions
   Ask about bugs, security, performance, SOLID principles, OWASP, etc.
   I will respond with a structured finding and remediation.

3) Explain CodeVigil features
   Ask how agents work, what blast radius means, what diff scanning does, etc.

What I will NOT do:
   Invent commands that do not exist.
   Guess at file paths you have not mentioned.
   Pretend to have capabilities outside the three above.\
"""

_COMMANDS_RESPONSE = """\
CodeVigil Commands

scan <path>
  Run the full 6-phase pipeline on a local path or GitHub URL.

  Options:
    --brd <file>         Verify code against a BRD markdown file
    --diff               Incremental scan — changed files only
    --diff --base <ref>  Diff against a specific git branch or commit
    --agents <list>      Run specific agents (architect, developer, qa, devexp, doc)
    --format <pdf|html>  Set report output format
    --provider <alias>   Override LLM provider

triage <path>
  Dry-run dependency map and blast radius analysis. No LLM calls, no cost.

  Options:
    --top <n>   Show top N riskiest files (default 20)
    --json      Output raw JSON instead of formatted table

verify <brd_file>
  Standalone BRD verification against an existing session database.

  Options:
    --session <db>     Path to existing scan session .db file
    --provider <alias> Override LLM provider

report <session_db>
  Regenerate HTML or PDF report from an existing scan. No LLM calls.

  Options:
    --output <filename>  Custom output filename

providers
  Display all registered LLM providers, their aliases, and required env vars.

Type commands directly with / prefix:  /scan . --diff
Or just describe what you want in plain English.\
"""

_AGENTS_RESPONSE = """\
CodeVigil Agents

Five specialized agents review your code in two waves.

Wave 1 — Independent analysis:

  architect   Software Architect Agent
              OWASP Top 10 security vulnerabilities, system architecture,
              scalability risks, infrastructure readiness.

  developer   Senior Developer Agent
              SOLID principles, anti-patterns, naming conventions,
              error handling, clean code practices.

Wave 2 — Context-aware corroboration (reads Wave 1 findings):

  qa          QA Engineer Agent
              Test coverage gaps, regression risks, race conditions,
              edge cases, missing boundary tests.

  devexp      DevExperience Agent
              API ergonomics, usability, developer documentation quality.

  doc         Product Manager Agent
              Per-module summaries, BRD requirement verification.

Corroboration Engine:
  If two or more agents flag the same issue independently,
  it is automatically elevated to CRITICAL severity.

Run specific agents:  scan . --agents architect,qa
Run all agents:       scan .  (default)\
"""

_HOW_IT_WORKS_RESPONSE = """\
How CodeVigil Works

Phase 1 — Ingestion
  Reads and indexes all Python and Node.js source files in the target.

Phase 2 — Dependency Mapping
  Builds a full import graph. Files imported by many others get a high
  blast radius score — issues there are automatically elevated in severity.

Phase 3 — Agent Review (Wave 1)
  Architect and Developer agents analyze each file independently.

Phase 4 — Agent Review (Wave 2)
  QA and DevExperience agents read Wave 1 findings and corroborate or
  add new findings with additional context.

Phase 5 — Severity Elevation
  Corroboration Engine: findings flagged by 2+ agents → CRITICAL.
  Blast Radius Engine: findings in high-import files get elevated.

Phase 6 — Reporting
  Final findings exported as HTML or PDF report, ranked by severity.

Incremental Mode (--diff):
  Only changed files and files that import them are re-analyzed.
  Saves tokens and time on large codebases.\
"""

_GREETING_RESPONSE = """\
CodeVigil AI — ready.

Tell me what to do in plain English, or type /help to see all commands.\
"""

_PROVIDERS_RESPONSE = """\
Supported LLM Providers

  openai       OpenAI (GPT-4o, GPT-4, etc.)         Requires: OPENAI_API_KEY
  gemini       Google Gemini (default)               Requires: GEMINI_API_KEY
  anthropic    Anthropic Claude                      Requires: ANTHROPIC_API_KEY
  ollama       Local Ollama models                   Requires: Ollama running locally
  huggingface  HuggingFace Inference API             Requires: HF_API_KEY

Use a specific provider:
  scan . --provider anthropic
  verify brd.md --provider openai

Run the providers command to see full alias and capability table:
  providers\
"""

_DIFF_RESPONSE = """\
Incremental Scanning (--diff)

Instead of scanning the entire codebase, CodeVigil performs a git-aware
diff and analyzes only:

  1. Files that were changed since the base ref
  2. Files that import those changed files (blast radius propagation)

This saves significant time and token cost on large repos.

Usage:
  scan . --diff                    Diff against HEAD (last commit)
  scan . --diff --base main        Diff against the main branch
  scan . --diff --base abc1234     Diff against a specific commit hash

Combine with other options:
  scan . --diff --agents qa --format pdf\
"""

_BRD_RESPONSE = """\
BRD Verification

CodeVigil can verify your codebase against a Business Requirements
Document (BRD) written in Markdown.

The Product Manager agent checks each requirement and marks it as:
  [MET]      — implementation found
  [PARTIAL]  — partially implemented
  [MISSING]  — no implementation found

Run BRD verification inline during a scan:
  scan . --brd requirements.md

Run BRD verification standalone against an existing scan session:
  verify requirements.md --session codevigil_session.db

This lets you tweak requirements and re-verify without re-running
the full LLM scan (no additional token cost).\
"""


# ── Pattern → response mapping ────────────────────────────────────────────────
# Each entry: (compiled_regex, response_string)
# Checked in order — first match wins.

_PATTERNS: list[tuple[re.Pattern, str]] = [
    # Capabilities / what can you do
    (re.compile(
        r"\b(capabilit|what can you do|what do you do|what are you|"
        r"who are you|what is codevigil|tell me (about|what)|"
        r"what('s| is) your|how can you help|what (can|do) (i|you)|"
        r"features|abilities|functions|what('s| is) available)\b",
        re.I
    ), _CAPABILITIES_RESPONSE),

    # Commands list
    (re.compile(
        r"\b(commands?|list commands?|show commands?|"
        r"what commands?|available commands?|all commands?|"
        r"command reference|how do i run|how to (use|run|scan))\b",
        re.I
    ), _COMMANDS_RESPONSE),

    # Agents
    (re.compile(
        r"\b(agents?|what (are|is) (the )?agents?|"
        r"which agents?|agent (list|types?|names?|roles?)|"
        r"architect|devexp|devexperience|"
        r"wave[s ]?\d|corroboration|how (do )?agents? work)\b",
        re.I
    ), _AGENTS_RESPONSE),

    # How it works / pipeline
    (re.compile(
        r"\b(how (does|do) (it|codevigil) work|"
        r"how (does|do) (the )?scan work|pipeline|phases?|"
        r"what happens (during|when)|explain (the )?(scan|process|pipeline)|"
        r"blast radius|severity elevation)\b",
        re.I
    ), _HOW_IT_WORKS_RESPONSE),

    # Providers
    (re.compile(
        r"\b(providers?|llm providers?|which (llm|models?|providers?)|"
        r"supported (models?|providers?|llms?)|"
        r"openai|gemini|anthropic|ollama|huggingface)\b",
        re.I
    ), _PROVIDERS_RESPONSE),

    # Diff / incremental scanning
    (re.compile(
        r"\b(diff|incremental|changed files?|"
        r"git diff|only (changed|modified)|"
        r"what (does|is) (--diff|diff)|diff (scan|mode))\b",
        re.I
    ), _DIFF_RESPONSE),

    # BRD
    (re.compile(
        r"\b(brd|business requirements?|requirements? doc|"
        r"verify (requirements?|brd)|what (is|does) brd|"
        r"requirements? verification)\b",
        re.I
    ), _BRD_RESPONSE),

    # Greetings
    (re.compile(
        r"^(hi|hello|hey|howdy|sup|greetings?|good (morning|afternoon|evening)|"
        r"yo|hiya|what'?s? up)[.!?]?$",
        re.I
    ), _GREETING_RESPONSE),
]


# ── Public interface ──────────────────────────────────────────────────────────

@dataclass
class GuardedResponse:
    """A response produced by the guard without calling the LLM."""
    text: str
    category: str  # Which pattern category matched — useful for logging


def intercept(user_message: str) -> Optional[GuardedResponse]:
    """
    Check whether the user message matches a known question pattern.

    Returns a GuardedResponse if a match is found (do NOT call the LLM).
    Returns None if no match — fall through to LLM inference as normal.

    Args:
        user_message: Raw text from the user input field.

    Returns:
        GuardedResponse with .text to display, or None.
    """
    msg = user_message.strip()
    if not msg:
        return None

    for pattern, response in _PATTERNS:
        if pattern.search(msg):
            # Derive a readable category name from the pattern source
            category = pattern.pattern.split("|")[0].strip(r"\b(")
            return GuardedResponse(text=response, category=category)

    return None
