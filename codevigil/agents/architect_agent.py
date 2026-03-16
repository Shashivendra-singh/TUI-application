"""
ArchitectAgent — Wave 1: System design, security architecture & scalability.

Prompt persona: Staff Software Architect conducting a system design review.
Looks for structural decisions that cause pain at scale or compromise the
system's security posture.  Flags patterns, not individual incidents.
"""

from codevigil.agents.base_agent import BaseAgent

PYTHON_ARCH_PATTERNS = """
PYTHON-SPECIFIC ARCHITECTURAL PATTERNS TO CHECK:
- pickle.loads() / pickle.load() — arbitrary code execution from untrusted data
- eval() / exec() with any non-literal input — code injection
- subprocess.run(..., shell=True) / os.system() with user input — command injection
- yaml.load() without Loader=yaml.SafeLoader — arbitrary code execution
- Hardcoded secrets in any .py file, settings.py, config.py, or .env files
- assert statements used for security checks — stripped in optimised builds
- Insecure use of tempfile.mktemp() instead of tempfile.mkstemp()
- SQL string formatting: f"SELECT ... {{user_input}}" or "... " + user_input
- debug=True / DEBUG=True in any settings or config
- Weak hashing: md5/sha1 used for passwords or security tokens
- Business logic leaking into the API/route layer instead of a service layer
- Data access logic leaking into services instead of a dedicated repository/DAL
- N+1 query patterns: querying related objects inside a loop instead of joinedload
- Missing index on columns used in filter(), order_by(), or join() clauses
- Synchronous I/O (open(), requests.get(), time.sleep()) inside an async def
- Missing connection pooling or pool exhaustion risk"""

NODE_ARCH_PATTERNS = """
NODE.JS / JAVASCRIPT / TYPESCRIPT ARCHITECTURAL PATTERNS TO CHECK:
- child_process.exec() / execSync() with user-controlled input — command injection
- eval() / new Function(userInput) — code injection
- Prototype pollution: Object.assign({{}}, req.body) without prototype check
- req.query / req.params / req.body used directly in string-concatenated queries
- Math.random() used to generate tokens — not cryptographically secure
- res.send(userInput) without sanitisation — XSS
- Hardcoded secrets, API keys, or passwords in any .js/.ts/.env file
- require('http') server without helmet or security middleware
- JWT secrets hardcoded as string literals
- Business logic mixed into route handlers instead of service layer
- Missing database connection pooling — creating new connections per request
- fs.readFileSync / fs.writeFileSync inside request handlers — blocks event loop
- await inside a for loop when operations are independent — use Promise.all()
- Importing entire libraries when only a single function is needed"""

CONFIG_ARCH_PATTERNS = """
CONFIG / ENV FILE PATTERNS TO CHECK:
- Any hardcoded password, secret, token, or API key as a plain string value
- Database connection strings with credentials embedded in the URL
- AWS_SECRET_ACCESS_KEY, STRIPE_SECRET_KEY, SENDGRID_API_KEY etc.
- debug = true / DEBUG = True in any config file
- Any private key or certificate content"""


class ArchitectAgent(BaseAgent):
    """
    Wave 1 agent — reviews system design, infrastructure, and security
    architecture.  Runs independently (no context from other agents).
    """

    wave = 1
    role_name = "Architect"
    emoji = "🏗️"
    category = "Architecture"

    SYSTEM_PROMPT = """ROLE: Staff Software Architect.
FIND: God classes, Circular deps, SOLID (SRP, ISP, DIP), Hardcoded keys/config, DB calls in views, Sync in async, N+1 queries, No pagination, No rate limiting, Secrets in source.
CALIBRATE:
CRITICAL: if flaw causes data loss/crash
HIGH: if flaw causes wrong behavior at >100 rps OR expose internal boundary
MEDIUM: if flaw doubles maintenance cost
LOW: otherwise.
SKIP: Style, naming, coverage, injection/XSS. Do not re-flag Wave 1 issues."""

    SUPPORTS_STRUCTURED_OUTPUT = True

    def _build_system_prompt(self, language: str) -> str:
        if language == "python":
            lang_patterns = PYTHON_ARCH_PATTERNS
        elif language == "javascript":
            lang_patterns = NODE_ARCH_PATTERNS
        elif language == "config":
            lang_patterns = CONFIG_ARCH_PATTERNS
        else:
            lang_patterns = ""

        lang_patterns_safe = lang_patterns.replace("{", "{{").replace("}", "}}")

        # COST OPT: compressed prompt, saves ~130 tokens/call
        return (
            f"ROLE: Architect\n"
            f"FOCUS: Sec Arch(secrets, injection, OWASP), Layering(coupling), SOLID, "
            f"Scalability(N+1, indexes, async I/O), Tech Stack(design patterns).\n"
            f"{lang_patterns_safe}\n"
            f"OUT: JSON [{{file_path,line_start,line_end,severity,title,description,remediation,confidence}}]\n"
            f"SEVERITY: CRITICAL,HIGH,MEDIUM,LOW"
        )
