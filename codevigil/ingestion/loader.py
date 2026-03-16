import os
import shutil
import subprocess
from pathlib import Path
from typing import Generator, Any, Union
import fnmatch
from rich.console import Console


try:
    import pathspec
    _PATHSPEC_AVAILABLE = True
except ImportError:
    _PATHSPEC_AVAILABLE = False

console = Console()


class ProjectLoader:
    """
    Phase 1: Ingestion.
    Handles loading the codebase from local or remote sources and applies triage filters.
    Supports Python and Node.js/TypeScript projects. Respects .gitignore rules.
    """
    def __init__(self, sandbox_dir: Path):
        self.sandbox_dir = sandbox_dir
        self.project_root = sandbox_dir / "repo"
        self._gitignore_spec = None  # populated after load()

        # Dirs excluded from ANALYSIS chains (quality/security/performance).
        # Tests and migrations are excluded here — they're not relevant to code quality
        # review and would waste tokens. They ARE included in get_summary_manifest().
        self.analysis_ignored_dirs = {
            # Python
            'node_modules', '.venv', 'venv', 'env', '.git', '__pycache__',
            'dist', 'build', 'bin', 'obj', '.idea', '.vscode', '.pytest_cache',
            'alembic', 'migrations', 'tests',
            '.egg-info', '.eggs', 'htmlcov', '.mypy_cache', '.ruff_cache',
            # Node.js / frontend
            '.next', '.nuxt', 'coverage', '.turbo', 'out', '.svelte-kit',
            'storybook-static', '.parcel-cache', '.cache',
        }

        # Dirs excluded from EVERYTHING — junk useless for both analysis and BRD.
        self.always_ignored_dirs = {
            'node_modules', '.venv', 'venv', 'env', '.git', '__pycache__',
            'dist', 'build', 'bin', 'obj', '.idea', '.vscode', '.pytest_cache',
            '.egg-info', '.eggs', 'htmlcov', '.mypy_cache', '.ruff_cache',
            '.next', '.nuxt', 'coverage', '.turbo', 'out', '.svelte-kit',
            'storybook-static', '.parcel-cache', '.cache',
        }

        self.ignored_extensions = {
            # Binaries and media
            '.exe', '.pyc', '.pyo', '.png', '.jpg', '.jpeg', '.gif', '.svg',
            '.ico', '.pdf', '.zip', '.tar', '.gz', '.db', '.sqlite', '.wasm',
            '.ttf', '.woff', '.woff2', '.eot', '.mp4', '.mp3', '.webp',
            # Lock files — huge, no analysis value
            '.lock',  # covers yarn.lock, Cargo.lock etc.
        }

        # Filenames to skip regardless of extension
        self.ignored_filenames = {
            'package-lock.json',
            'yarn.lock',
            'pnpm-lock.yaml',
            'poetry.lock',
            'Pipfile.lock',
        }

        # Minified file patterns — skip files ending in .min.js, .min.css etc.
        self.minified_suffixes = {'.min.js', '.min.css', '.min.mjs'}

    def load(self, source: str, token: str = None) -> Path:
        """Entry point to clone or copy the project into the sandbox."""
        if source.startswith(("http://", "https://", "git@")):
            root = self._clone_github(source, token)
        else:
            root = self._copy_local(source)
        # Always try to load .gitignore after the project is available
        self._load_gitignore()
        return root

    def _clone_github(self, url: str, token: str = None) -> Path:
        """Clones a GitHub repo with --depth 1 to minimise disk usage."""
        console.print(f"🌐 [blue]Cloning repository:[/blue] {url}")

        if token:
            if url.startswith("https://"):
                url = url.replace("https://", f"https://{token}@")

        try:
            subprocess.run(
                ["git", "clone", "--depth", "1", url, str(self.project_root)],
                check=True, capture_output=True, text=True
            )
            return self.project_root
        except subprocess.CalledProcessError as e:
            console.print(f"[bold red]Error cloning repo:[/bold red] {e.stderr}")
            raise

    def _copy_local(self, path: str) -> Path:
        """Copies a local directory into the isolated sandbox."""
        src_path = Path(path).resolve()
        if not src_path.exists():
            raise FileNotFoundError(f"Local path not found: {src_path}")

        console.print(f"📂 [blue]Loading local project from:[/blue] {src_path}")
        shutil.copytree(
            src_path, self.project_root,
            dirs_exist_ok=True,
            ignore=shutil.ignore_patterns(*self.always_ignored_dirs)
        )
        return self.project_root

    def _load_gitignore(self) -> None:
        """
        Parse the project's .gitignore file and compile it into a pathspec matcher.
        If pathspec is not installed or .gitignore doesn't exist, silently skips.
        """
        if not _PATHSPEC_AVAILABLE:
            return

        gitignore_path = self.project_root / ".gitignore"
        if not gitignore_path.exists():
            return

        try:
            patterns = gitignore_path.read_text(encoding="utf-8", errors="ignore").splitlines()
            # Filter out blank lines and comments
            valid_patterns = [
                line for line in patterns
                if line.strip() and not line.strip().startswith("#")
            ]
            self._gitignore_spec = pathspec.PathSpec.from_lines("gitignore", valid_patterns)
            console.print(
                f"   ↳ [dim].gitignore loaded — {len(valid_patterns)} pattern(s) active[/dim]"
            )
        except Exception as exc:
            console.print(f"   ↳ [yellow]Warning: could not parse .gitignore: {exc}[/yellow]")
            self._gitignore_spec = None

    def _is_gitignored(self, file_path: Path) -> bool:
        """Return True if the file matches a .gitignore pattern."""
        if self._gitignore_spec is None:
            return False
        try:
            relative = file_path.relative_to(self.project_root)
            return self._gitignore_spec.match_file(str(relative))
        except ValueError:
            return False

    def get_file_manifest(self) -> Generator[Path, None, None]:
        """
        ANALYSIS manifest — quality, security, performance chains.
        Excludes tests/, alembic/, and generated dirs.
        """
        yield from self._walk(self.analysis_ignored_dirs)

    def get_summary_manifest(self) -> Generator[Path, None, None]:
        """
        FULL manifest — summary chain only.
        Includes tests/ and alembic/ so the BRD verifier has evidence
        for testing and migration requirements.
        """
        yield from self._walk(self.always_ignored_dirs)

    def should_exclude(self, file_path_or_str: Any, scan_depth: str = "2") -> bool:
        """
        Check if a file should be excluded based on name, extension,
        or smart patterns. Matches both strings and Path objects.
        """
        import fnmatch
        
        # Normalize input to a Path relative to project root string (for fnmatch)
        if isinstance(file_path_or_str, Path):
            try:
                # If absolute, make relative to project_root
                if file_path_or_str.is_absolute():
                    rel_path = str(file_path_or_str.relative_to(self.project_root))
                else:
                    rel_path = str(file_path_or_str)
            except ValueError:
                rel_path = str(file_path_or_str)
        else:
            rel_path = str(file_path_or_str)
            
        path_obj = Path(rel_path)
        name = path_obj.name
        suffix = path_obj.suffix.lower()

        # 1. Ignored filenames
        if name in self.ignored_filenames:
            return True

        # 2. Ignored extensions
        if suffix in self.ignored_extensions:
            return True

        # 3. Minified files
        if any(name.lower().endswith(s) for s in self.minified_suffixes):
            return True

        # 4. Smart patterns (globs etc. on both filename AND path)
        smart_patterns = {
            ".DS_Store", "Thumbs.db", ".gitignore", ".gitattributes",
            "robots.txt", "favicon.ico", "*.log", "*.bak", "alembic.ini",
            "migrations/*", "alembic/versions/*", "tests/*", "uv.lock", ".env",
            "alembic/*",
        }
        for pattern in smart_patterns:
            # Match filename or full relative path
            if fnmatch.fnmatch(name, pattern) or fnmatch.fnmatch(rel_path, pattern):
                return True

        # 5. Gitignored (only if it's a real file in project)
        full_p = self.project_root / path_obj
        if full_p.exists() and self._is_gitignored(full_p):
            return True

        # 6. Size cap (50MB) - check only if exists
        try:
            if full_p.exists() and full_p.is_file() and full_p.stat().st_size > 50 * 1024 * 1024:
                return True
        except (AttributeError, OSError):
            pass

        return False


    def _walk(self, ignored_dirs: set) -> Generator[Path, None, None]:
        """Shared directory walker with configurable ignore list and .gitignore support."""
        import fnmatch
        for root, dirs, files in os.walk(self.project_root):
            # Prune in-place — prevents os.walk from descending into ignored dirs
            dirs[:] = [d for d in dirs if d not in ignored_dirs]

            for file in files:
                file_path = Path(root) / file
                if not self.should_exclude(file_path):
                    yield file_path