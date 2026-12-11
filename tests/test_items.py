"""Knowledge capture & inspection tests: creation, listing, show, validation, persistence."""

import io
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

SRC_DIR = Path(__file__).resolve().parent.parent / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from e01 import repository
from e01.cli import main
from e01.db import init_db
from e01.models import (
    ItemNotFoundError,
    KnowledgeItem,
    ProjectNotFoundError,
    ValidationError,
)


class ItemTestCase(unittest.TestCase):
    """Base fixture providing an isolated temporary database per test."""

    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "items.db"

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def open_db(self):
        return init_db(self.db_path)


class TestKnowledgeItemRepository(ItemTestCase):
    """Repository-level tests for knowledge items."""

    def test_create_valid_knowledge_item(self) -> None:
        conn = self.open_db()
        try:
            repository.create_project(conn, "SONAR")
            item = repository.create_knowledge_item(
                conn,
                project_name="SONAR",
                title="Persistent telemetry",
                content="Previous work explored device registration and telemetry storage.",
            )
            self.assertIsInstance(item, KnowledgeItem)
            self.assertEqual(item.entry_code, "K-001")
            self.assertEqual(item.project_name, "SONAR")
            self.assertEqual(item.title, "Persistent telemetry")
            self.assertIn("device registration", item.content)
            self.assertTrue(item.created_at)
            self.assertTrue(item.updated_at)
        finally:
            conn.close()

    def test_stable_sequential_identifiers(self) -> None:
        conn = self.open_db()
        try:
            repository.create_project(conn, "SONAR")
            repository.create_project(conn, "Syaahi")

            item1 = repository.create_knowledge_item(conn, "SONAR", "Title 1", "Content 1")
            item2 = repository.create_knowledge_item(conn, "Syaahi", "Title 2", "Content 2")
            item3 = repository.create_knowledge_item(conn, "SONAR", "Title 3", "Content 3")

            self.assertEqual(item1.entry_code, "K-001")
            self.assertEqual(item2.entry_code, "K-002")
            self.assertEqual(item3.entry_code, "K-003")
        finally:
            conn.close()

    def test_reject_item_for_nonexistent_project(self) -> None:
        conn = self.open_db()
        try:
            with self.assertRaises(ProjectNotFoundError):
                repository.create_knowledge_item(
                    conn,
                    project_name="GHOST",
                    title="Orphan Title",
                    content="Orphan Content",
                )
        finally:
            conn.close()

    def test_reject_empty_title_and_content(self) -> None:
        conn = self.open_db()
        try:
            repository.create_project(conn, "NAV")
            with self.assertRaises(ValidationError):
                repository.create_knowledge_item(conn, "NAV", "", "Valid content")
            with self.assertRaises(ValidationError):
                repository.create_knowledge_item(conn, "NAV", "   ", "Valid content")
            with self.assertRaises(ValidationError):
                repository.create_knowledge_item(conn, "NAV", "Valid title", "")
            with self.assertRaises(ValidationError):
                repository.create_knowledge_item(conn, "NAV", "Valid title", "   ")
        finally:
            conn.close()

    def test_content_is_never_silently_truncated(self) -> None:
        conn = self.open_db()
        try:
            repository.create_project(conn, "NAV")
            long_content = "Line of data\n" * 500 + "END_OF_KNOWLEDGE"
            item = repository.create_knowledge_item(conn, "NAV", "Large Entry", long_content)

            fetched = repository.get_knowledge_item(conn, item.entry_code)
            self.assertEqual(fetched.content, long_content)
        finally:
            conn.close()

    def test_get_knowledge_item_by_code_and_id(self) -> None:
        conn = self.open_db()
        try:
            repository.create_project(conn, "SONAR")
            created = repository.create_knowledge_item(conn, "SONAR", "Title", "Body")

            # Look up by exact code
            by_code = repository.get_knowledge_item(conn, "K-001")
            self.assertEqual(by_code.title, "Title")

            # Look up case-insensitively
            by_lower = repository.get_knowledge_item(conn, "k-001")
            self.assertEqual(by_lower.title, "Title")

            # Look up by numeric ID
            by_id = repository.get_knowledge_item(conn, str(created.id))
            self.assertEqual(by_id.title, "Title")
        finally:
            conn.close()

    def test_get_nonexistent_item_raises(self) -> None:
        conn = self.open_db()
        try:
            with self.assertRaises(ItemNotFoundError):
                repository.get_knowledge_item(conn, "K-999")
        finally:
            conn.close()

    def test_list_knowledge_items_by_project(self) -> None:
        conn = self.open_db()
        try:
            repository.create_project(conn, "NAV")
            repository.create_project(conn, "SONAR")

            repository.create_knowledge_item(conn, "NAV", "Nav Item 1", "Body 1")
            repository.create_knowledge_item(conn, "SONAR", "Sonar Item 1", "Body 2")
            repository.create_knowledge_item(conn, "NAV", "Nav Item 2", "Body 3")

            nav_items = repository.list_knowledge_items_by_project(conn, "NAV")
            self.assertEqual(len(nav_items), 2)
            self.assertEqual([i.title for i in nav_items], ["Nav Item 1", "Nav Item 2"])

            sonar_items = repository.list_knowledge_items_by_project(conn, "SONAR")
            self.assertEqual(len(sonar_items), 1)
            self.assertEqual(sonar_items[0].title, "Sonar Item 1")
        finally:
            conn.close()

    def test_list_items_for_empty_project_returns_empty_list(self) -> None:
        conn = self.open_db()
        try:
            repository.create_project(conn, "EMPTY")
            items = repository.list_knowledge_items_by_project(conn, "EMPTY")
            self.assertEqual(items, [])
        finally:
            conn.close()

    def test_list_items_for_nonexistent_project_raises(self) -> None:
        conn = self.open_db()
        try:
            with self.assertRaises(ProjectNotFoundError):
                repository.list_knowledge_items_by_project(conn, "GHOST")
        finally:
            conn.close()

    def test_items_persist_across_reopen(self) -> None:
        conn = self.open_db()
        repository.create_project(conn, "SONAR")
        repository.create_knowledge_item(conn, "SONAR", "Telemetry", "Stored data")
        conn.close()

        reopened = self.open_db()
        try:
            item = repository.get_knowledge_item(reopened, "K-001")
            self.assertEqual(item.title, "Telemetry")
            self.assertEqual(item.project_name, "SONAR")
            self.assertEqual(item.content, "Stored data")
        finally:
            reopened.close()


class TestKnowledgeItemCLI(ItemTestCase):
    """CLI tests for 'e01 item add', 'e01 item list', and 'e01 item show'."""

    def run_cli(self, argv):
        out = io.StringIO()
        err = io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = main(["--db", str(self.db_path)] + argv)
        return code, out.getvalue(), err.getvalue()

    def test_cli_item_add_with_flags(self) -> None:
        self.run_cli(["project", "add", "SONAR"])
        code, out, _ = self.run_cli(
            ["item", "add", "--project", "SONAR", "--title", "Persistent telemetry", "--content", "Previous work..."]
        )
        self.assertEqual(code, 0)
        self.assertIn("Knowledge entry created: K-001", out)
        self.assertIn("Project: SONAR", out)

    def test_cli_item_add_interactive_prompts(self) -> None:
        self.run_cli(["project", "add", "NAV"])
        with patch("builtins.input", side_effect=["Interactive Title", "Interactive Content"]):
            code, out, _ = self.run_cli(["item", "add", "--project", "NAV"])
        self.assertEqual(code, 0)
        self.assertIn("Knowledge entry created: K-001", out)
        self.assertIn("Title: Interactive Title", out)

    def test_cli_item_add_to_nonexistent_project_fails(self) -> None:
        code, _, err = self.run_cli(
            ["item", "add", "--project", "GHOST", "--title", "T", "--content", "C"]
        )
        self.assertEqual(code, 1)
        self.assertIn("Project 'GHOST' does not exist", err)

    def test_cli_item_list_for_project(self) -> None:
        self.run_cli(["project", "add", "SONAR"])
        self.run_cli(["item", "add", "--project", "SONAR", "--title", "Item 1", "--content", "C1"])
        self.run_cli(["item", "add", "--project", "SONAR", "--title", "Item 2", "--content", "C2"])

        code, out, _ = self.run_cli(["item", "list", "--project", "SONAR"])
        self.assertEqual(code, 0)
        self.assertIn("2 knowledge entries for project 'SONAR'", out)
        self.assertIn("K-001: Item 1", out)
        self.assertIn("K-002: Item 2", out)

    def test_cli_item_list_empty_project(self) -> None:
        self.run_cli(["project", "add", "EMPTY"])
        code, out, _ = self.run_cli(["item", "list", "--project", "EMPTY"])
        self.assertEqual(code, 0)
        self.assertIn("No knowledge entries found for project 'EMPTY'", out)

    def test_cli_item_list_nonexistent_project_fails(self) -> None:
        code, _, err = self.run_cli(["item", "list", "--project", "GHOST"])
        self.assertEqual(code, 1)
        self.assertIn("Project 'GHOST' does not exist", err)

    def test_cli_item_show(self) -> None:
        self.run_cli(["project", "add", "SONAR"])
        self.run_cli(
            ["item", "add", "--project", "SONAR", "--title", "Persistent telemetry", "--content", "Detailed telemetry body."]
        )

        code, out, _ = self.run_cli(["item", "show", "K-001"])
        self.assertEqual(code, 0)
        self.assertIn("Entry: K-001", out)
        self.assertIn("Project: SONAR", out)
        self.assertIn("Title: Persistent telemetry", out)
        self.assertIn("Detailed telemetry body.", out)

    def test_cli_item_show_nonexistent_id_fails(self) -> None:
        code, _, err = self.run_cli(["item", "show", "K-999"])
        self.assertEqual(code, 1)
        self.assertIn("Knowledge entry 'K-999' not found", err)

    def test_cli_item_without_subcommand_is_usage_error(self) -> None:
        out = io.StringIO()
        err = io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            with self.assertRaises(SystemExit) as ctx:
                main(["--db", str(self.db_path), "item"])
        self.assertEqual(ctx.exception.code, 2)


if __name__ == "__main__":
    unittest.main()