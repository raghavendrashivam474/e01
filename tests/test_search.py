"""Deterministic search tests: cross-project search, project filter, escaping, case-insensitivity."""

import io
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

SRC_DIR = Path(__file__).resolve().parent.parent / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from e01 import repository
from e01.cli import main
from e01.db import init_db
from e01.models import ProjectNotFoundError, ValidationError


class SearchTestCase(unittest.TestCase):
    """Base fixture providing an isolated temporary database with multi-project data."""

    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "search.db"
        conn = init_db(self.db_path)
        try:
            repository.create_project(conn, "NAV", "Navigation system")
            repository.create_project(conn, "SONAR", "Sonar exploration")
            repository.create_project(conn, "Syaahi", "Text and ink experiments")

            repository.create_knowledge_item(
                conn,
                project_name="SONAR",
                title="Persistent telemetry",
                content="Previous work explored device registration and persistent telemetry storage.",
            )
            repository.create_knowledge_item(
                conn,
                project_name="Syaahi",
                title="Data persistence",
                content="Previous experiments explored persistent structured storage locally.",
            )
            repository.create_knowledge_item(
                conn,
                project_name="NAV",
                title="Route Planning",
                content="Waypoints and obstacle avoidance algorithms for navigation.",
            )
        finally:
            conn.close()

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def open_db(self):
        return init_db(self.db_path)


class TestSearchRepository(SearchTestCase):
    """Repository-level search tests."""

    def test_search_matches_across_multiple_projects(self) -> None:
        conn = self.open_db()
        try:
            results = repository.search_knowledge_items(conn, "persistent")
            self.assertEqual(len(results), 2)
            self.assertEqual(results[0].entry_code, "K-001")
            self.assertEqual(results[0].project_name, "SONAR")
            self.assertEqual(results[1].entry_code, "K-002")
            self.assertEqual(results[1].project_name, "Syaahi")
        finally:
            conn.close()

    def test_search_substring_stem_matches_both(self) -> None:
        conn = self.open_db()
        try:
            # "persist" matches both "Persistent telemetry" and "Data persistence"
            results = repository.search_knowledge_items(conn, "persist")
            self.assertEqual(len(results), 2)
        finally:
            conn.close()

    def test_search_matches_in_title(self) -> None:
        conn = self.open_db()
        try:
            results = repository.search_knowledge_items(conn, "Route")
            self.assertEqual(len(results), 1)
            self.assertEqual(results[0].entry_code, "K-003")
            self.assertEqual(results[0].project_name, "NAV")
        finally:
            conn.close()

    def test_search_matches_in_content(self) -> None:
        conn = self.open_db()
        try:
            results = repository.search_knowledge_items(conn, "obstacle")
            self.assertEqual(len(results), 1)
            self.assertEqual(results[0].entry_code, "K-003")
            self.assertEqual(results[0].project_name, "NAV")
        finally:
            conn.close()

    def test_search_is_ascii_case_insensitive(self) -> None:
        conn = self.open_db()
        try:
            upper = repository.search_knowledge_items(conn, "TELEMETRY")
            lower = repository.search_knowledge_items(conn, "telemetry")
            mixed = repository.search_knowledge_items(conn, "TeLeMeTrY")
            self.assertEqual(len(upper), 1)
            self.assertEqual(upper, lower)
            self.assertEqual(lower, mixed)
        finally:
            conn.close()

    def test_search_with_project_filter(self) -> None:
        conn = self.open_db()
        try:
            results = repository.search_knowledge_items(conn, "persistent", project_name="SONAR")
            self.assertEqual(len(results), 1)
            self.assertEqual(results[0].entry_code, "K-001")
            self.assertEqual(results[0].project_name, "SONAR")
        finally:
            conn.close()

    def test_search_with_nonexistent_project_filter_raises(self) -> None:
        conn = self.open_db()
        try:
            with self.assertRaises(ProjectNotFoundError):
                repository.search_knowledge_items(conn, "persistent", project_name="GHOST")
        finally:
            conn.close()

    def test_search_literal_wildcards_are_escaped(self) -> None:
        conn = self.open_db()
        try:
            repository.create_knowledge_item(
                conn,
                project_name="NAV",
                title="100% Complete_Spec",
                content="Progress was 100% and item_code was valid.",
            )
            percent_results = repository.search_knowledge_items(conn, "100%")
            self.assertEqual(len(percent_results), 1)
            self.assertEqual(percent_results[0].title, "100% Complete_Spec")

            underscore_results = repository.search_knowledge_items(conn, "Complete_Spec")
            self.assertEqual(len(underscore_results), 1)
            self.assertEqual(underscore_results[0].title, "100% Complete_Spec")
        finally:
            conn.close()

    def test_search_empty_query_raises_validation_error(self) -> None:
        conn = self.open_db()
        try:
            with self.assertRaises(ValidationError):
                repository.search_knowledge_items(conn, "")
            with self.assertRaises(ValidationError):
                repository.search_knowledge_items(conn, "   ")
        finally:
            conn.close()

    def test_search_no_matches_returns_empty_list(self) -> None:
        conn = self.open_db()
        try:
            results = repository.search_knowledge_items(conn, "QuantumComputing")
            self.assertEqual(results, [])
        finally:
            conn.close()


class TestSearchCLI(SearchTestCase):
    """CLI tests for 'e01 search'."""

    def run_cli(self, argv):
        out = io.StringIO()
        err = io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = main(["--db", str(self.db_path)] + argv)
        return code, out.getvalue(), err.getvalue()

    def test_cli_search_global_finds_cross_project(self) -> None:
        code, out, _ = self.run_cli(["search", "persistent"])
        self.assertEqual(code, 0)
        self.assertIn("2 results found.", out)
        self.assertIn("K-001 | SONAR", out)
        self.assertIn("Persistent telemetry", out)
        self.assertIn("K-002 | Syaahi", out)
        self.assertIn("Data persistence", out)

    def test_cli_search_with_project_filter(self) -> None:
        code, out, _ = self.run_cli(["search", "persistent", "--project", "SONAR"])
        self.assertEqual(code, 0)
        self.assertIn("1 result found.", out)
        self.assertIn("K-001 | SONAR", out)
        self.assertNotIn("Syaahi", out)

    def test_cli_search_no_results(self) -> None:
        code, out, _ = self.run_cli(["search", "UnmatchedConcept"])
        self.assertEqual(code, 0)
        self.assertIn("No results found for 'UnmatchedConcept'.", out)

    def test_cli_search_empty_query_fails_cleanly(self) -> None:
        code, _, err = self.run_cli(["search", "   "])
        self.assertEqual(code, 1)
        self.assertIn("Search query cannot be empty", err)

    def test_cli_search_nonexistent_project_fails_cleanly(self) -> None:
        code, _, err = self.run_cli(["search", "telemetry", "--project", "GHOST"])
        self.assertEqual(code, 1)
        self.assertIn("Project 'GHOST' does not exist", err)


if __name__ == "__main__":
    unittest.main()