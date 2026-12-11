"""Command-line interface for E01."""

import argparse
import sys
from typing import List, Optional

from e01 import __version__
from e01 import repository
from e01.db import init_db
from e01.models import E01Error


def build_parser() -> argparse.ArgumentParser:
    """Construct the top-level argument parser for E01."""
    parser = argparse.ArgumentParser(
        prog="e01",
        description="E01: Local-first connected knowledge exploration registry.",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"e01 {__version__}",
    )
    parser.add_argument(
        "--db",
        dest="db_path",
        default=None,
        help="Path to the SQLite database file (defaults to E01_DB_PATH or data/e01.db).",
    )

    subparsers = parser.add_subparsers(dest="command")

    # --- project (Block 3) --------------------------------------------------
    project_parser = subparsers.add_parser("project", help="Manage registered projects.")
    project_subparsers = project_parser.add_subparsers(dest="project_command", required=True)

    project_add = project_subparsers.add_parser("add", help="Register a new project.")
    project_add.add_argument(
        "name",
        help="Unique project name (uniqueness is ASCII case-insensitive).",
    )
    project_add.add_argument(
        "--description",
        default=None,
        help="Optional short description of the project.",
    )

    project_subparsers.add_parser("list", help="List all registered projects.")

    # --- item / search (wired in Blocks 4 and 5) -----------------------------
    subparsers.add_parser("item", help="Capture, list, and inspect knowledge entries.")
    subparsers.add_parser("search", help="Search knowledge entries across projects.")

    return parser


def _handle_project_command(args: argparse.Namespace) -> int:
    """Execute 'project' subcommands: add, list."""
    if args.project_command == "add":
        conn = init_db(args.db_path)
        try:
            project = repository.create_project(conn, args.name, args.description)
        finally:
            conn.close()
        print(f"Project created: {project.name}")
        if project.description:
            print(f"Description: {project.description}")
        return 0

    if args.project_command == "list":
        conn = init_db(args.db_path)
        try:
            projects = repository.list_projects(conn)
        finally:
            conn.close()
        if not projects:
            print("No projects registered yet.")
            print("Register one with: e01 project add <name>")
            return 0
        count = len(projects)
        print(f"{count} project{'s' if count != 1 else ''} registered:")
        print()
        for project in projects:
            line = f"- {project.name}"
            if project.description:
                line += f" - {project.description}"
            print(line)
            print(f"  created: {project.created_at}")
        return 0

    return 2


def main(argv: Optional[List[str]] = None) -> int:
    """Execute the E01 CLI and return an exit status code."""
    parser = build_parser()
    args = parser.parse_args(argv)

    if not args.command:
        parser.print_help()
        return 0

    try:
        if args.command == "project":
            return _handle_project_command(args)
        if args.command == "item":
            print(
                "Error: 'item' commands are not implemented yet (planned in E01-S01 Block 4).",
                file=sys.stderr,
            )
            return 2
        if args.command == "search":
            print(
                "Error: 'search' is not implemented yet (planned in E01-S01 Block 5).",
                file=sys.stderr,
            )
            return 2
    except E01Error as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    parser.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())