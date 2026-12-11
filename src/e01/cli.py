"""Command-line interface for E01."""

import argparse
import sys
from typing import List, Optional

from e01 import __version__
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

    # Placeholders to be wired in Blocks 3, 4, and 5
    subparsers.add_parser("project", help="Manage registered projects.")
    subparsers.add_parser("item", help="Capture, list, and inspect knowledge entries.")
    subparsers.add_parser("search", help="Search knowledge entries across projects.")

    return parser


def main(argv: Optional[List[str]] = None) -> int:
    """Execute the E01 CLI and return an exit status code."""
    parser = build_parser()
    args = parser.parse_args(argv)

    if not args.command:
        parser.print_help()
        return 0

    try:
        print(f"Command '{args.command}' is not yet implemented.", file=sys.stderr)
        return 2
    except E01Error as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())