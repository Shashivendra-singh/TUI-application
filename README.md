# 🛡️ CodeVigil — Senior-Level AI Code Reviewer

**CodeVigil** is an AI-powered code review CLI tool that performs deep, multi-perspective analysis of your codebase. It simulates a review from a team of senior engineers — Architect, Developer, QA, DevExperience, and Product Manager — to catch security vulnerabilities, bugs, performance issues, and code quality problems.

---

## ✨ Features

- **6-Phase Review Pipeline** — Ingestion → Mapping → Diff Resolution → Review → Elevation → Reporting
- **5 AI Agent Perspectives** — Architect, Developer, QA Engineer, DevExperience, Product Manager
- **Multi-Provider LLM Support** — Google Gemini, OpenAI GPT, Anthropic Claude, HuggingFace, Ollama (local)
- **Diff-Only Mode** — Analyse only changed + impacted files (blast-radius aware)
- **BRD Verification** — Verify code against business requirements documents
- **PDF Reporting** — Auto-generated audit reports with severity metrics
- **Dependency Graph** — Maps imports and dependant counts for risk elevation
- **PR Review Plugin** — Hybrid rule + AI engine for GitHub PR reviews (inline comments, risk scoring)

---

## 📋 Prerequisites

| Requirement | Version | Notes |
|---|---|---|
| **Python** | ≥ 3.12 | Check with `python3 --version` |
| **pip** | Latest | Comes with Python |
| **Git** | Any | Required for diff mode and GitHub URL scanning |
| **cairo** (optional) | Any | Required for PDF reports. Install via `brew install cairo pkg-config` |
| **LLM API Key** | — | At least one provider API key (see [Providers](#-supported-providers)) |

---

## 🚀 Quick Start

### 1. Clone the repository

```bash
git clone https://github.com/your-org/CodeVigil.git
cd CodeVigil

# Pull the bundled SmolLM2 local chat model via Git LFS
git lfs install
git lfs pull
```

### 2. Create and activate a virtual environment

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install system dependencies (macOS)

```bash
brew install cairo pkg-config
```

### 4. Install CodeVigil

```bash
pip install -e .
```

### 5. Set your API key

```bash
# Google Gemini (recommended — generous free tier)
export GOOGLE_API_KEY="your-gemini-api-key"

# Or OpenAI
export OPENAI_API_KEY="your-openai-key"

# Or Anthropic
export ANTHROPIC_API_KEY="your-anthropic-key"
```

Get your keys:
- **Gemini**: https://aistudio.google.com/apikey
- **OpenAI**: https://platform.openai.com/api-keys
- **Anthropic**: https://console.anthropic.com/

### 6. Run your first scan

```bash
codevigil scan ./my-project --provider gemini-2.5-pro
```

---

## 📖 Usage

### CLI Mode (default)

```bash
# Scan current directory
codevigil scan .

# Scan only changed files (fast, cost-efficient)
codevigil scan . --diff

# Full scan with BRD verification
codevigil scan . --brd requirements.md --style strict

# Dry-run risk analysis (no LLM calls)
codevigil triage .

# View token spend
codevigil costs
```

### TUI Mode (interactive)

```bash
# Launch interactive terminal UI
codevigil tui

# Or use the shortcut flag
codevigil --tui

# Or use the dedicated entry point
cvtui
```

**Options:**
| Flag | Default | Description |
|---|---|---|
| `--provider, -p` | `gemini` | LLM provider alias |
| `--diff, -d` | `false` | Enable diff-only mode |
| `--base` | `main` | Git ref to diff against |
| `--head` | `HEAD` | Git ref for current state |
| `--brd, -b` | — | Path to a BRD file for verification |

### `triage` — Dry-Run (No LLM Costs)

Preview which files would be scanned and their blast radius without making any LLM calls.

```bash
codevigil triage ./my-project
codevigil triage ./my-project --top 10
codevigil triage ./my-project --json | jq '.[:5]'
```

### `verify` — Standalone BRD Verification

Parse a Business Requirements Document and verify it against an existing scan session.

```bash
codevigil verify requirements.md
codevigil verify requirements.md --session ./previous_scan.db --provider gemini-2.5-pro
```

### `report` — Regenerate PDF Report

Regenerate a PDF report from a previous scan session — no LLM calls needed.

```bash
codevigil report ./my_scan_session.db --output final_report.pdf
```

### `providers` — List Available LLM Providers

```bash
codevigil providers
```

---

## 🤖 Supported Providers

| Provider | CLI Aliases | Env Variable | Structured Output |
|---|---|---|---|
| **Google Gemini** | `gemini-2.5-pro`, `gemini-3-flash-preview`, `gemini-3.1-flash-lite-preview`, `gemini-3.1-pro-preview` | `GOOGLE_API_KEY` | ✅ Native |
| **OpenAI** | `gpt-4.1`, `gpt-5`, `gpt-5-mini`, `gpt-5-nano`, `gpt-5.2`, `gpt-5.2-pro` | `OPENAI_API_KEY` | ✅ Native |
| **Anthropic** | `claude-haiku-4-5`, `claude-opus-4-6`, `claude-sonnet-4-6` | `ANTHROPIC_API_KEY` | ✅ Native |
| **HuggingFace** | `codellama`, `deepseek`, `qwen2.5`, `qwen3`, `stablecode`, `starcoder2` | `HUGGINGFACEHUB_API_TOKEN` | ⚠️ Repair loop |
| **Ollama** (local) | `llama`, `llama3`, `phi`, `codestral`, `mistral` | None (local) | ⚠️ Repair loop |

> **Tip:** Gemini is recommended for demos and testing due to its generous free tier.

---

## 🏗️ Architecture

### 6-Phase Pipeline

```
Phase 1: Ingestion     → Clone/load repo, detect tech stack
Phase 2: Mapping        → Build dependency graph, compute blast radius
Phase 3: Diff (opt.)    → Resolve changed + impacted files
Phase 4: Review         → Multi-agent AI analysis (Architect → Developer → QA → DX → PM)
Phase 5: Elevation      → Promote HIGH→CRITICAL for high-blast-radius files
Phase 6: Reporting      → Generate PDF audit report
```

### AI Agent Roles

| Agent | Focus Area |
|---|---|
| 🏗️ **Architect** | System design, patterns, scalability, coupling |
| 👨‍💻 **Developer** | Bugs, edge cases, error handling, logic |
| 🧪 **QA Engineer** | Test coverage, testability, quality assurance |
| 🎨 **DevExperience** | Readability, naming, documentation, DX |
| 📋 **Product Manager** | BRD compliance, feature completeness |

### PR Reviewer Plugin (GitHub Integration)

Located in `codevigil/plugins/pr_reviewer/`, the PR review engine provides:

- **Hybrid Analysis** — Deterministic rules (regex + AST) → AI validation on high-risk chunks
- **Rule Engine** — Catches eval(), SQL injection, bare excepts, hardcoded secrets, unsafe YAML, etc.
- **Sensitive Data Scanner** — Detects leaked API keys, passwords, tokens
- **Dependency Scanner** — Flags known vulnerable packages
- **AI Validation** — Two-pass self-consistency with patch validation
- **Risk Scoring** — Per-PR risk report with severity levels
- **GitHub Posting** — Inline comments, summary tables, Check Run annotations
- **Caching & Learning** — Diff cache, AI result cache, historical module risk DB

---

## 📁 Project Structure

```
CodeVigil/
├── main.py                     # Simple entrypoint
├── pyproject.toml              # Package config & dependencies
├── codevigil/
│   ├── cli.py                  # Typer CLI (scan, triage, verify, report, providers)
│   ├── core/
│   │   ├── orchestrator.py     # 6-Phase pipeline engine
│   │   ├── mapper.py           # Dependency graph builder
│   │   ├── session.py          # SQLite session manager
│   │   ├── sandbox.py          # Temporary sandbox for cloned repos
│   │   └── schemas.py          # Pydantic schemas
│   ├── agents/
│   │   ├── architect_agent.py  # Architecture & design review
│   │   ├── developer_agent.py  # Bug & logic review
│   │   ├── qa_agent.py         # Test coverage & quality
│   │   ├── devexperience_agent.py  # DX & readability
│   │   └── product_manager_agent.py  # BRD verification
│   ├── providers/
│   │   ├── google_provider.py  # Gemini integration
│   │   ├── openai_provider.py  # GPT integration
│   │   ├── anthropic_provider.py  # Claude integration
│   │   ├── huggingface_provider.py
│   │   └── ollama_provider.py  # Local LLM
│   ├── ingestion/              # Repo loading & tech stack detection
│   ├── plugins/
│   │   └── pr_reviewer/        # GitHub PR review engine
│   │       ├── pipeline/       # Review pipeline orchestrator
│   │       ├── engines/        # Rule, AI, hybrid, risk engines
│   │       ├── diff/           # Parser, chunker, semantic analysis
│   │       ├── filters/        # File filter, PR limits
│   │       ├── context/        # RAG context retrieval
│   │       ├── cache/          # Diff & AI result caching
│   │       ├── learning/       # Historical module risk DB
│   │       └── review/         # Formatter, commenter, deduplicator
│   └── reporting/              # PDF report generation
└── tests/                      # Test suite
```

---

## ⚠️ Rate Limits

If you hit `429 RESOURCE_EXHAUSTED` errors (especially on the Gemini free tier), you have a few options:

1. **Use a paid API plan** — Upgrade at https://ai.google.dev/pricing
2. **Switch providers** — `--provider gpt-5-mini` or `--provider claude-haiku-4-5`
3. **Use `triage` first** — Preview scan scope without LLM calls, then scan a smaller target
4. **Use diff mode** — `--diff --base main` to only scan changed files

---

## 🧪 Running Tests

```bash
source .venv/bin/activate
pip install -e ".[dev]"
pytest
```

---

## 🛠️ Development

```bash
# Clone and set up
git clone https://github.com/your-org/CodeVigil.git
cd CodeVigil
python3 -m venv .venv
source .venv/bin/activate
brew install cairo pkg-config
pip install -e .

# Run in dev
codevigil scan ./my-project --provider gemini-2.5-pro
```

### Adding a New LLM Provider

1. Create a new file in `codevigil/providers/` (e.g., `my_provider.py`)
2. Extend `BaseProvider` from `codevigil/providers/base.py`
3. Register your aliases in `MODEL_ALIASES`
4. It will auto-appear in `codevigil providers`

---

## 📄 License

This project is proprietary. All rights reserved.

---

## 🙋 Troubleshooting

| Problem | Solution |
|---|---|
| `command not found: codevigil` | Activate the venv: `source .venv/bin/activate` |
| `pip install` fails with `pycairo` error | Install cairo: `brew install cairo pkg-config` |
| `Unknown provider 'gemini'` | Use full alias: `--provider gemini-2.5-pro` |
| `429 RESOURCE_EXHAUSTED` | Hit rate limit — wait, switch providers, or use a paid plan |
| `externally-managed-environment` | You're not in a venv. Run `source .venv/bin/activate` first |
