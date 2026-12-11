"""Project registry tests: creation, listing, validation, duplicates, persistence."""

import io
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

# Make src/ importable regardless of how the tests are invoked.
SRC_DIR = Path(__file__).resolve().parent.parent / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from e01 import repository
from e01.cli import main
from e01.db import init_db
from e01.models import DuplicateProjectError, Project, ValidationError


class ProjectTestCase(unittest.TestCase):
    """Base fixture providing an isolated temporary database per test."""

    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "projects.db"

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def open_db(self):
        return init_db(self.db_path)


class TestProjectRepository(ProjectTestCase):
    """Repository-level behaviour: validation, uniqueness, persistence."""

    def test_create_valid_project(self) -> None:
        conn = self.open_db()
        try:
            project = repository.create_project(conn, "NAV")
            self.assertIsInstance(project, Project)
            self.assertEqual(project.name, "NAV")
            self.assertEqual(project.description, "")
            self.assertTrue(project.created_at)
            count = conn.execute("SELECT COUNT(*) AS c FROM projects").fetchone()["c"]
            self.assertEqual(count, 1)
        finally:
            conn.close()

    def test_create_project_with_description(self) -> None:
        conn = self.open_db()
        try:
            project = repository.create_project(conn, "SONAR", "Sonar experiments")
            self.assertEqual(project.description, "Sonar experiments")
        finally:
            conn.close()

    def test_project_name_is_stripped(self) -> None:
        conn = self.open_db()
        try:
            project = repository.create_project(conn, "  Syaahi  ")
            self.assertEqual(project.name, "Syaahi")
        finally:
            conn.close()

    def test_reject_empty_and_whitespace_names(self) -> None:
        conn = self.open_db()
        try:
            with self.assertRaises(ValidationError):
                repository.create_project(conn, "")
            with self.assertRaises(ValidationError):
                repository.create_project(conn, "   ")
            count = conn.execute("SELECT COUNT(*) AS c FROM projects").fetchone()["c"]
            self.assertEqual(count, 0)
        finally:
            conn.close()

    def test_reject_duplicate_project_name(self) -> None:
        conn = self.open_db()
        try:
            repository.create_project(conn, "NAV")
            with self.assertRaises(DuplicateProjectError):
                repository.create_project(conn, "NAV")
            count = conn.execute("SELECT COUNT(*) AS c FROM projects").fetchone()["c"]
            self.assertEqual(count, 1)
        finally:
            conn.close()

    def test_duplicate_check_is_ascii_case_insensitive(self) -> None:
        conn = self.open_db()
        try:
            repository.create_project(conn, "NAV")
            with self.assertRaises(DuplicateProjectError):
                repository.create_project(conn, "nav")
        finally:
            conn.close()

    def test_original_name_case_is_preserved(self) -> None:
        conn = self.open_db()
        try:
            repository.create_project(conn, "Syaahi")
            projects = repository.list_projects(conn)
            self.assertEqual(projects[0].name, "Syaahi")
        finally:
            conn.close()

    def test_list_projects_empty(self) -> None:
        conn = self.open_db()
        try:
            self.assertEqual(repository.list_projects(conn), [])
        finally:
            conn.close()

    def test_list_projects_sorted_case_insensitively(self) -> None:
        conn = self.open_db()
        try:
            repository.create_project(conn, "Syaahi")
            repository.create_project(conn, "NAV")
            repository.create_project(conn, "SONAR")
            names = [p.name for p in repository.list_projects(conn)]
            self.assertEqual(names, ["NAV", "SONAR", "Syaahi"])
        finally:
            conn.close()

    def test_projects_persist_across_reopen(self) -> None:
        conn = self.open_db()
        repository.create_project(conn, "NAV")
        repository.create_project(conn, "SONAR")
        conn.close()

        reopened = self.open_db()
        try:
            names = [p.name for p in repository.list_projects(reopened)]
            self.assertEqual(names, ["NAV", "SONAR"])
        finally:
            reopened.close()


class TestProjectCLI(ProjectTestCase):
    """CLI-level behaviour for 'e01 project add' and 'e01 project list'."""

    def run_cli(self, argv):
        out = io.StringIO()
        err = io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = main(["--db", str(self.db_path)] + argv)
        return code, out.getvalue(), err.getvalue()

    def test_cli_add_project(self) -> None:
        code, out, _ = self.run_cli(["project", "add", "NAV"])
        self.assertEqual(code, 0)
        self.assertIn("Project created: NAV", out)

    def test_cli_add_project_with_description(self) -> None:
        code, out, _ = self.run_cli(
            ["project", "add", "SONAR", "--description", "Sonar experiments"]
        )
        self.assertEqual(code, 0)
        self.assertIn("Project created: SONAR", out)
        self.assertIn("Description: Sonar experiments", out)

    def test_cli_add_duplicate_project_fails_cleanly(self) -> None:
        self.run_cli(["project", "add", "NAV"])
        code, _, err = self.run_cli(["project", "add", "NAV"])
        self.assertEqual(code, 1)
        self.assertIn("already exists", err)

    def test_cli_add_case_variant_duplicate_fails_cleanly(self) -> None:
        self.run_cli(["project", "add", "NAV"])
        code, _, err = self.run_cli(["project", "add", "nav"])
        self.assertEqual(code, 1)
        self.assertIn("already exists", err)

    def test_cli_add_empty_name_fails_cleanly(self) -> None:
        code, _, err = self.run_cli(["project", "add", "   "])
        self.assertEqual(code, 1)
        self.assertIn("Error:", err)

    def test_cli_list_empty_registry(self) -> None:
        code, out, _ = self.run_cli(["project", "list"])
        self.assertEqual(code, 0)
        self.assertIn("No projects registered", out)

    def test_cli_list_shows_registered_projects(self) -> None:
        self.run_cli(["project", "add", "NAV"])
        self.run_cli(["project", "add", "SONAR", "--description", "Sonar experiments"])
        code, out, _ = self.run_cli(["project", "list"])
        self.assertEqual(code, 0)
        self.assertIn("2 projects registered", out)
        self.assertIn("NAV", out)
        self.assertIn("SONAR", out)
        self.assertIn("Sonar experiments", out)

    def test_cli_project_without_subcommand_is_usage_error(self) -> None:
        out = io.StringIO()
        err = io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            with self.assertRaises(SystemExit) as ctx:
                main(["--db", str(self.db_path), "project"])
        self.assertEqual(ctx.exception.code, 2)


if __name__ == "__main__":
    unittest.main()