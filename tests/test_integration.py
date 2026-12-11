"""End-to-end integration and restart persistence tests for E01."""

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SRC_DIR = Path(__file__).resolve().parent.parent / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from e01 import repository
from e01.db import get_connection, init_db
from e01.models import DuplicateProjectError, ItemNotFoundError, ProjectNotFoundError


class TestEndToEndWorkflow(unittest.TestCase):
    """Verify the full E01 lifecycle across process restarts with isolated databases."""

    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "e2e.db"

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_end_to_end_lifecycle_with_db_reopen(self) -> None:
        """Execute full workflow: create projects -> store entries -> reopen -> search -> inspect."""
        # 1. Initialize and register projects
        conn1 = init_db(self.db_path)
        try:
            p_nav = repository.create_project(conn1, "NAV", "Navigation system")
            p_sonar = repository.create_project(conn1, "SONAR", "Sonar acoustic analysis")
            p_syaahi = repository.create_project(conn1, "Syaahi", "Ink and knowledge experiments")

            self.assertEqual(p_nav.name, "NAV")
            self.assertEqual(p_sonar.name, "SONAR")
            self.assertEqual(p_syaahi.name, "Syaahi")

            # 2. Add knowledge entries to SONAR and Syaahi
            item1 = repository.create_knowledge_item(
                conn1,
                project_name="SONAR",
                title="Persistent telemetry",
                content="Previous work explored device registration and persistent telemetry storage.",
            )
            item2 = repository.create_knowledge_item(
                conn1,
                project_name="Syaahi",
                title="Data persistence",
                content="Previous experiments explored persistent structured storage locally.",
            )
            self.assertEqual(item1.entry_code, "K-001")
            self.assertEqual(item2.entry_code, "K-002")
        finally:
            conn1.close()  # Simulate application shutdown

        # 3. Simulate application restart by opening a new connection
        conn2 = get_connection(self.db_path)
        try:
            # 4. Verify project listing persists
            projects = repository.list_projects(conn2)
            self.assertEqual(len(projects), 3)
            project_names = [p.name for p in projects]
            self.assertEqual(project_names, ["NAV", "SONAR", "Syaahi"])

            # 5. Global search across all projects finds cross-project results
            search_results = repository.search_knowledge_items(conn2, "persistent")
            self.assertEqual(len(search_results), 2)
            self.assertEqual(search_results[0].entry_code, "K-001")
            self.assertEqual(search_results[0].project_name, "SONAR")
            self.assertEqual(search_results[1].entry_code, "K-002")
            self.assertEqual(search_results[1].project_name, "Syaahi")

            # 6. Project-filtered search narrows results accurately
            sonar_only = repository.search_knowledge_items(conn2, "persistent", project_name="SONAR")
            self.assertEqual(len(sonar_only), 1)
            self.assertEqual(sonar_only[0].entry_code, "K-001")
            self.assertEqual(sonar_only[0].project_name, "SONAR")

            # 7. Inspect retrieved entry from SONAR while operating in NAV context
            inspected = repository.get_knowledge_item(conn2, "K-001")
            self.assertEqual(inspected.entry_code, "K-001")
            self.assertEqual(inspected.project_name, "SONAR")
            self.assertEqual(inspected.title, "Persistent telemetry")
            self.assertIn("device registration and persistent telemetry storage", inspected.content)
            self.assertTrue(inspected.created_at)
            self.assertTrue(inspected.updated_at)
        finally:
            conn2.close()

    def test_subprocess_cli_workflow(self) -> None:
        """Execute full CLI commands via independent OS subprocesses."""
        env = os.environ.copy()
        env["PYTHONPATH"] = str(SRC_DIR)

        def run_cmd(*args: str) -> subprocess.CompletedProcess:
            return subprocess.run(
                [sys.executable, "-m", "e01", "--db", str(self.db_path)] + list(args),
                capture_output=True,
                text=True,
                env=env,
                check=False,
            )

        # 1. Register projects in separate processes
        res = run_cmd("project", "add", "NAV")
        self.assertEqual(res.returncode, 0)
        self.assertIn("Project created: NAV", res.stdout)

        res = run_cmd("project", "add", "SONAR", "--description", "Sonar systems")
        self.assertEqual(res.returncode, 0)
        self.assertIn("Project created: SONAR", res.stdout)

        res = run_cmd("project", "add", "Syaahi")
        self.assertEqual(res.returncode, 0)
        self.assertIn("Project created: Syaahi", res.stdout)

        # 2. Add knowledge items in separate processes
        res = run_cmd(
            "item", "add",
            "--project", "SONAR",
            "--title", "Persistent telemetry",
            "--content", "Previous work explored device registration and persistent telemetry storage.",
        )
        self.assertEqual(res.returncode, 0)
        self.assertIn("Knowledge entry created: K-001", res.stdout)

        res = run_cmd(
            "item", "add",
            "--project", "Syaahi",
            "--title", "Data persistence",
            "--content", "Previous experiments explored persistent structured storage locally.",
        )
        self.assertEqual(res.returncode, 0)
        self.assertIn("Knowledge entry created: K-002", res.stdout)

        # 3. List projects
        res = run_cmd("project", "list")
        self.assertEqual(res.returncode, 0)
        self.assertIn("3 projects registered:", res.stdout)

        # 4. Search globally
        res = run_cmd("search", "persistent")
        self.assertEqual(res.returncode, 0)
        self.assertIn("2 results found.", res.stdout)
        self.assertIn("K-001 | SONAR", res.stdout)
        self.assertIn("K-002 | Syaahi", res.stdout)

        # 5. Search with project filter
        res = run_cmd("search", "persistent", "--project", "SONAR")
        self.assertEqual(res.returncode, 0)
        self.assertIn("1 result found.", res.stdout)
        self.assertIn("K-001 | SONAR", res.stdout)
        self.assertNotIn("Syaahi", res.stdout)

        # 6. Show item
        res = run_cmd("item", "show", "K-001")
        self.assertEqual(res.returncode, 0)
        self.assertIn("Entry: K-001", res.stdout)
        self.assertIn("Project: SONAR", res.stdout)
        self.assertIn("Title: Persistent telemetry", res.stdout)
        self.assertIn("Previous work explored device registration", res.stdout)


if __name__ == "__main__":
    unittest.main()