import sqlite3
import threading
import uuid
from contextlib import contextmanager


class SessionManager:
    """
    Manages the SQLite database for the scan session.
    Provides thread-safe connections and initializes the schema.
    """
    def __init__(self, db_path=":memory:"):
        # Unique ID for this scan session — used to attribute findings to a specific run
        self.session_id = str(uuid.uuid4())

        # Named shared memory URI so all threads see the same in-memory database
        self.db_path = (
            "file:codevigil_memdb?mode=memory&cache=shared"
            if db_path == ":memory:"
            else db_path
        )
        self.local = threading.local()
        self._init_schema()

    @contextmanager
    def get_connection(self):
        """
        Yields a thread-local database connection.
        Commits on clean exit, rolls back on exception.
        """
        if not hasattr(self.local, "conn"):
            # uri=True is required to parse the shared memory connection string
            self.local.conn = sqlite3.connect(
                self.db_path, uri=True, check_same_thread=False
            )
            self.local.conn.row_factory = sqlite3.Row
            # WAL mode allows concurrent reads + writes across threads,
            # preventing "database table is locked" during parallel agent execution.
            self.local.conn.execute("PRAGMA journal_mode=WAL")
            self.local.conn.execute("PRAGMA busy_timeout=5000")

        try:
            yield self.local.conn
            self.local.conn.commit()   # Auto-commit on clean exit
        except Exception as e:
            self.local.conn.rollback()
            raise e

    def _init_schema(self):
        """Creates all tables required for the 6-phase pipeline."""
        with self.get_connection() as conn:
            conn.executescript("""
                -- Phase 2: Dependency Graph Edges
                CREATE TABLE IF NOT EXISTS dep_graph (
                    source_file TEXT,
                    target_file TEXT,
                    UNIQUE(source_file, target_file)
                );

                -- Phase 2 & 3: File Summaries and Blast Radius
                CREATE TABLE IF NOT EXISTS module_summaries (
                    file_path   TEXT PRIMARY KEY,
                    purpose     TEXT,
                    key_functions TEXT,
                    dependant_count INTEGER DEFAULT 0
                );

                -- Phase 3: AI Review Findings
                -- session_id links every finding back to the scan run that produced it
                -- UNIQUE(session_id, file_path, title) prevents duplicate findings when
                -- the same issue is flagged by multiple chains (e.g. .env flagged twice)
                CREATE TABLE IF NOT EXISTS findings (
                    id           INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id   TEXT,
                    file_path    TEXT,
                    line_start   INTEGER,
                    line_end     INTEGER,
                    severity     TEXT,
                    category     TEXT,
                    agent        TEXT,
                    title        TEXT,
                    description  TEXT,
                    remediation  TEXT,
                    confidence   REAL,
                    impact_scope TEXT,
                    UNIQUE(session_id, file_path, title, line_start, agent)
                );

                -- Phase 4: BRD Verification
                CREATE TABLE IF NOT EXISTS brd_requirements (
                    id          INTEGER PRIMARY KEY AUTOINCREMENT,
                    requirement TEXT,
                    status      TEXT,
                    evidence    TEXT
                );

                -- Hardening: Chat History
                CREATE TABLE IF NOT EXISTS chat_history (
                    id          INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id  TEXT NOT NULL,
                    role        TEXT NOT NULL,  -- 'user'|'assistant'|'system'
                    content     TEXT NOT NULL,
                    timestamp   TEXT NOT NULL,
                    metadata    TEXT DEFAULT '{}'
                );

                -- Hardening: Persistence across restarts
                CREATE TABLE IF NOT EXISTS kv_store (
                    key TEXT PRIMARY KEY,
                    value TEXT
                );
            """)

    def append_message(
        self,
        session_id: str,
        role: str,
        content: str,
        metadata: dict = None
    ) -> int:
        """Saves a chat message to history. Returns total rows or -1 on failure."""
        import json
        from datetime import datetime
        try:
            with self.get_connection() as conn:
                cursor = conn.execute(
                    "INSERT INTO chat_history (session_id, role, content, timestamp, metadata) VALUES (?, ?, ?, ?, ?)",
                    (session_id, role, content, datetime.now().isoformat(), json.dumps(metadata or {}))
                )
                return cursor.lastrowid
        except Exception as e:
            # Audit requirement: log and return -1 on failure
            print(f"Failed to append message: {e}")
            return -1

    def get_messages(self, session_id: str, limit: int = 100) -> list[dict]:
        """Returns messages ordered by timestamp ascending."""
        try:
            with self.get_connection() as conn:
                rows = conn.execute(
                    "SELECT * FROM chat_history WHERE session_id = ? ORDER BY timestamp ASC LIMIT ?",
                    (session_id, limit)
                ).fetchall()
                return [dict(r) for r in rows]
        except Exception as e:
            print(f"Failed to get messages: {e}")
            return []

    def get_or_create_session_id(self) -> str:
        """Returns the current session_id from KV store or creates a new one."""
        try:
            with self.get_connection() as conn:
                row = conn.execute("SELECT value FROM kv_store WHERE key = 'current_session_id'").fetchone()
                if row:
                    self.session_id = row["value"]
                    return self.session_id
                
                # Create and persist new session_id
                conn.execute(
                    "INSERT OR REPLACE INTO kv_store (key, value) VALUES ('current_session_id', ?)",
                    (self.session_id,)
                )
                return self.session_id
        except Exception:
            return self.session_id