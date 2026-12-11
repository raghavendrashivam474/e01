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

    # --- item (Block 4) -----------------------------------------------------
    item_parser = subparsers.add_parser("item", help="Capture, list, and inspect knowledge entries.")
    item_subparsers = item_parser.add_subparsers(dest="item_command", required=True)

    item_add = item_subparsers.add_parser("add", help="Add a new knowledge entry.")
    item_add.add_argument("--project", required=True, help="Target project name.")
    item_add.add_argument("--title", default=None, help="Knowledge entry title (prompted if omitted).")
    item_add.add_argument("--content", default=None, help="Knowledge entry content (prompted if omitted).")

    item_list = item_subparsers.add_parser("list", help="List knowledge entries for a project.")
    item_list.add_argument("--project", required=True, help="Target project name.")

    item_show = item_subparsers.add_parser("show", help="Inspect a knowledge entry by ID.")
    item_show.add_argument("entry_id", help="Knowledge entry identifier (e.g. K-001).")

    # --- search (Block 5) ---------------------------------------------------
    search_parser = subparsers.add_parser("search", help="Search knowledge entries across projects.")
    search_parser.add_argument("query", help="Text search query.")
    search_parser.add_argument("--project", default=None, help="Optional project name filter.")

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


def _handle_item_command(args: argparse.Namespace) -> int:
    """Execute 'item' subcommands: add, list, show."""
    if args.item_command == "add":
        title = args.title
        content = args.content

        if title is None:
            title = input("Title: ")
        if content is None:
            content = input("Content: ")

        conn = init_db(args.db_path)
        try:
            item = repository.create_knowledge_item(
                conn,
                project_name=args.project,
                title=title,
                content=content,
            )
        finally:
            conn.close()

        print(f"Knowledge entry created: {item.entry_code}")
        print(f"Project: {item.project_name}")
        print(f"Title: {item.title}")
        return 0

    if args.item_command == "list":
        conn = init_db(args.db_path)
        try:
            items = repository.list_knowledge_items_by_project(conn, args.project)
        finally:
            conn.close()

        if not items:
            print(f"No knowledge entries found for project '{args.project}'.")
            return 0

        count = len(items)
        print(f"{count} knowledge entr{'ies' if count != 1 else 'y'} for project '{args.project}':")
        print()
        for item in items:
            print(f"{item.entry_code}: {item.title}")
            print(f"  created: {item.created_at}")
        return 0

    if args.item_command == "show":
        conn = init_db(args.db_path)
        try:
            item = repository.get_knowledge_item(conn, args.entry_id)
        finally:
            conn.close()

        print(f"Entry: {item.entry_code}")
        print(f"Project: {item.project_name}")
        print(f"Title: {item.title}")
        print(f"Created: {item.created_at}")
        print(f"Updated: {item.updated_at}")
        print()
        print(item.content)
        return 0

    return 2


def _handle_search_command(args: argparse.Namespace) -> int:
    """Execute 'search' command across projects or filtered by project."""
    conn = init_db(args.db_path)
    try:
        results = repository.search_knowledge_items(
            conn,
            query=args.query,
            project_name=args.project,
        )
    finally:
        conn.close()

    scope_desc = f" in project '{args.project}'" if args.project else ""
    if not results:
        print(f"No results found for '{args.query}'{scope_desc}.")
        return 0

    count = len(results)
    print(f"{count} result{'s' if count != 1 else ''} found.")
    print()
    for res in results:
        print(f"{res.entry_code} | {res.project_name}")
        print(res.title)
        if res.snippet and res.snippet != res.title:
            print(f"  {res.snippet}")
        print()
    return 0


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
            return _handle_item_command(args)
        if args.command == "search":
            return _handle_search_command(args)
    except E01Error as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    parser.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())