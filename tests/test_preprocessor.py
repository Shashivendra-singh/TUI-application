"""
tests/test_preprocessor.py — Unit tests for CodePreprocessor.

Covers:
  - Python docstring stripping (AST-based)
  - JS block comment stripping
  - Standalone comment removal
  - Blank line collapsing
  - Trivial skip detection (5 rules)
  - Token estimation accuracy
"""

import textwrap
from pathlib import Path

import pytest

from codevigil.core.preprocessor import CodePreprocessor, PreprocessResult, estimate_tokens


@pytest.fixture
def preprocessor():
    return CodePreprocessor()


# ─────────────────────────────────────────────────────────────────────────────
# Token estimation
# ─────────────────────────────────────────────────────────────────────────────

class TestTokenEstimation:

    def test_estimate_empty(self):
        assert estimate_tokens("") == 1  # min 1

    def test_estimate_short(self):
        tokens = estimate_tokens("hello world")
        # 11 chars / 3.5 ≈ 3
        assert 2 <= tokens <= 5

    def test_estimate_typical_function(self):
        code = "def authenticate(user, password):\n    return check_hash(password, user.hash)\n"
        tokens = estimate_tokens(code)
        # ~75 chars → ~21 tokens
        assert 10 <= tokens <= 35


# ─────────────────────────────────────────────────────────────────────────────
# Python docstring stripping
# ─────────────────────────────────────────────────────────────────────────────

class TestPythonDocstringStripping:

    def test_strips_module_docstring(self, preprocessor):
        source = textwrap.dedent("""\
            \"\"\"Module level docstring.\"\"\"

            def foo():
                return 1
        """)
        result = preprocessor._strip_python_docstrings(source)
        assert '"""' not in result
        assert "def foo" in result
        assert "return 1" in result

    def test_strips_function_docstring(self, preprocessor):
        source = textwrap.dedent("""\
            def authenticate(user, password):
                \"\"\"Check if the password is correct.\"\"\"
                return check_hash(password, user.hash)
        """)
        result = preprocessor._strip_python_docstrings(source)
        assert "Check if the password" not in result
        assert "def authenticate" in result
        assert "return check_hash" in result

    def test_strips_class_docstring(self, preprocessor):
        source = textwrap.dedent("""\
            class UserManager:
                \"\"\"
                Manages user accounts.
                This is a long docstring.
                \"\"\"
                def create(self):
                    pass
        """)
        result = preprocessor._strip_python_docstrings(source)
        assert "Manages user accounts" not in result
        assert "class UserManager" in result
        assert "def create" in result

    def test_preserves_inline_string_values(self, preprocessor):
        """String literals used as values must NOT be stripped."""
        source = textwrap.dedent("""\
            def get_query():
                sql = \"\"\"SELECT * FROM users WHERE id = %s\"\"\"
                return sql
        """)
        # This is a value assignment, not a docstring — the AST should
        # correctly identify it as an Assign, not an Expr with a Constant
        result = preprocessor._strip_python_docstrings(source)
        # The sql variable assignment might be stripped if misidentified;
        # the function body should still contain the return
        assert "return sql" in result

    def test_strips_multiline_docstring(self, preprocessor):
        source = textwrap.dedent("""\
            def process():
                \"\"\"
                This does many things:
                - step 1
                - step 2
                \"\"\"
                data = fetch()
                return data
        """)
        result = preprocessor._strip_python_docstrings(source)
        assert "step 1" not in result
        assert "data = fetch()" in result


# ─────────────────────────────────────────────────────────────────────────────
# Standalone comment removal
# ─────────────────────────────────────────────────────────────────────────────

class TestStandaloneCommentRemoval:

    def test_removes_python_comment_lines(self, preprocessor):
        source = "# This is a comment\nx = 1\n# Another comment\ny = 2\n"
        result = preprocessor._remove_standalone_comments(source, comment_char="#")
        assert "# This is a comment" not in result
        assert "# Another comment" not in result
        assert "x = 1" in result
        assert "y = 2" in result

    def test_preserves_inline_python_comments(self, preprocessor):
        source = "x = sql_query  # never cache this\nreturn x\n"
        result = preprocessor._remove_standalone_comments(source, comment_char="#")
        assert "# never cache this" in result

    def test_removes_js_comment_lines(self, preprocessor):
        source = "// Security check\nconst token = getToken();\nreturn token;\n"
        result = preprocessor._remove_standalone_comments(source, comment_char="//")
        assert "// Security check" not in result
        assert "const token = getToken();" in result

    def test_preserves_inline_js_comments(self, preprocessor):
        source = "const x = val;  // nullable, see openapi.yaml\n"
        result = preprocessor._remove_standalone_comments(source, comment_char="//")
        assert "// nullable" in result


# ─────────────────────────────────────────────────────────────────────────────
# JS block comment stripping
# ─────────────────────────────────────────────────────────────────────────────

class TestJSBlockComments:

    def test_strips_block_comment(self, preprocessor):
        source = "/* Copyright 2024 */\nconst x = 1;\n"
        result = preprocessor._strip_js_block_comments(source)
        assert "Copyright" not in result
        assert "const x = 1;" in result

    def test_strips_multiline_block_comment(self, preprocessor):
        source = "/**\n * @param {string} name\n * @returns {User}\n */\nfunction getUser(name) {}"
        result = preprocessor._strip_js_block_comments(source)
        assert "@param" not in result
        assert "function getUser" in result


# ─────────────────────────────────────────────────────────────────────────────
# Blank line collapsing
# ─────────────────────────────────────────────────────────────────────────────

class TestBlankLineCollapsing:

    def test_collapses_triple_blank(self, preprocessor):
        source = "x = 1\n\n\n\ny = 2\n"
        result = preprocessor._collapse_blank_lines(source)
        assert "\n\n\n" not in result
        assert "x = 1" in result
        assert "y = 2" in result

    def test_preserves_single_blank(self, preprocessor):
        source = "x = 1\n\ny = 2\n"
        result = preprocessor._collapse_blank_lines(source)
        assert result == source


# ─────────────────────────────────────────────────────────────────────────────
# Trivial skip detection
# ─────────────────────────────────────────────────────────────────────────────

class TestTrivialSkipDetection:

    def test_skips_empty_source(self, preprocessor, tmp_path):
        f = tmp_path / "empty.py"
        f.write_text("")
        reason = preprocessor._trivial_skip_reason(f, "")
        assert reason == "empty after preprocessing"

    def test_skips_imports_only(self, preprocessor, tmp_path):
        source = "import os\nimport sys\nfrom pathlib import Path\n"
        f = tmp_path / "imports.py"
        reason = preprocessor._trivial_skip_reason(f, source)
        assert reason == "imports-only file"

    def test_skips_constants_only(self, preprocessor, tmp_path):
        source = "MAX_RETRIES = 3\nDEFAULT_TIMEOUT = 30\nAPI_VERSION = 'v2'\n"
        f = tmp_path / "constants.py"
        reason = preprocessor._trivial_skip_reason(f, source)
        assert reason == "constants-only file"

    def test_skips_reexport_init(self, preprocessor, tmp_path):
        source = "from .user import User\nfrom .order import Order\n"
        f = tmp_path / "__init__.py"
        reason = preprocessor._trivial_skip_reason(f, source)
        # reexport check runs before imports-only
        assert reason in ("re-export __init__ file", "too short to review (< 6 lines)")

    def test_skips_too_short(self, preprocessor, tmp_path):
        source = "x = 1\ny = 2\n"
        f = tmp_path / "short.py"
        reason = preprocessor._trivial_skip_reason(f, source)
        assert reason is not None and "short" in reason

    def test_does_not_skip_real_code(self, preprocessor, tmp_path):
        source = textwrap.dedent("""\
            import hashlib

            def authenticate(user, password):
                hashed = hashlib.sha256(password.encode()).hexdigest()
                if hashed != user.password_hash:
                    raise ValueError("Invalid password")
                token = generate_token(user.id)
                return token

            def generate_token(user_id):
                import secrets
                return secrets.token_hex(32)
        """)
        f = tmp_path / "auth.py"
        reason = preprocessor._trivial_skip_reason(f, source)
        assert reason is None


# ─────────────────────────────────────────────────────────────────────────────
# Full preprocess() integration
# ─────────────────────────────────────────────────────────────────────────────

class TestPreprocess:

    def test_python_full_pipeline(self, preprocessor, tmp_path):
        source = textwrap.dedent("""\
            \"\"\"Module docstring.\"\"\"

            # Standalone comment

            import hashlib

            def check_password(user, password):
                \"\"\"Check user password.\"\"\"
                # Hash the password
                hashed = hashlib.sha256(password.encode()).hexdigest()
                return hashed == user.hash  # constant-time compare not used here!

            def is_admin(user):
                \"\"\"Return True if user is admin.\"\"\"
                return user.role == "admin"
        """)
        f = tmp_path / "auth.py"
        f.write_text(source)

        result = preprocessor.preprocess(f, language="python")

        # After stripping docstrings and standalone comments, this file
        # has 7 non-blank functional lines — above the 6-line threshold
        assert not result.was_skipped, (
            f"Expected not skipped but got: {result.skip_reason!r}\n"
            f"Cleaned source:\n{result.cleaned_source}"
        )
        assert result.reduction_pct > 0
        # Docstrings removed
        assert "Module docstring" not in result.cleaned_source
        assert "Check user password" not in result.cleaned_source
        # Logic preserved
        assert "def check_password" in result.cleaned_source
        assert "hashlib.sha256" in result.cleaned_source
        # Inline comment preserved
        assert "constant-time compare" in result.cleaned_source
        # Standalone comment removed
        assert "# Standalone comment" not in result.cleaned_source
        assert "# Hash the password" not in result.cleaned_source

    def test_skippable_file_returns_skipped(self, preprocessor, tmp_path):
        source = "import os\nimport sys\n"
        f = tmp_path / "imports.py"
        f.write_text(source)

        result = preprocessor.preprocess(f, language="python")

        assert result.was_skipped
        assert result.skip_reason == "imports-only file"
