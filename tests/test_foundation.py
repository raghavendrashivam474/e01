"""Foundation tests for database initialization, PRAGMAs, and CLI entry point."""

import io
import sqlite3
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

# Ensure src/ is on sys.path even when tests/ is imported directly
SRC_DIR = Path(__file__).resolve().parent.parent / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from e01.cli import main
from e01.db import SCHEMA_VERSION, get_connection, init_db
from e01.models import DatabaseError


class TestDatabaseFoundation(unittest.TestCase):
    """Verify isolated SQLite initialization, foreign keys, and schema versioning."""

    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "test_e01.db"

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_init_db_creates_tables_and_sets_user_version(self) -> None:
        conn = init_db(self.db_path)
        try:
            self.assertTrue(self.db_path.exists())
            version = conn.execute("PRAGMA user_version").fetchone()[0]
            self.assertEqual(version, SCHEMA_VERSION)

            fk_enabled = conn.execute("PRAGMA foreign_keys").fetchone()[0]
            self.assertEqual(fk_enabled, 1)

            tables = {
                row["name"]
                for row in conn.execute(
                    "SELECT name FROM sqlite_master WHERE type='table'"
                ).fetchall()
            }
            self.assertIn("projects", tables)
            self.assertIn("knowledge_items", tables)
        finally:
            conn.close()

    def test_init_db_is_idempotent(self) -> None:
        conn1 = init_db(self.db_path)
        conn1.close()

        conn2 = init_db(self.db_path)
        try:
            version = conn2.execute("PRAGMA user_version").fetchone()[0]
            self.assertEqual(version, SCHEMA_VERSION)
        finally:
            conn2.close()

    def test_foreign_keys_enforced_on_every_connection(self) -> None:
        init_db(self.db_path).close()
        conn = get_connection(self.db_path)
        try:
            fk_enabled = conn.execute("PRAGMA foreign_keys").fetchone()[0]
            self.assertEqual(fk_enabled, 1)
            with self.assertRaises(sqlite3.IntegrityError):
                with conn:
                    conn.execute(
                        """
                        INSERT INTO knowledge_items
                            (entry_code, project_id, title, content, created_at, updated_at)
                        VALUES (?, ?, ?, ?, ?, ?)
                        """,
                        ("K-001", 999, "Orphan", "Should fail FK", "2026-01-01T00:00:00Z", "2026-01-01T00:00:00Z"),
                    )
        finally:
            conn.close()

    def test_init_db_rejects_newer_schema_version(self) -> None:
        conn = init_db(self.db_path)
        conn.execute("PRAGMA user_version = 99")
        conn.close()

        with self.assertRaises(DatabaseError):
            init_db(self.db_path)

    def test_cli_help_runs_cleanly(self) -> None:
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = main([])
        self.assertEqual(code, 0)
        self.assertIn("E01: Local-first connected knowledge exploration registry.", buf.getvalue())


if __name__ == "__main__":
    unittest.main()