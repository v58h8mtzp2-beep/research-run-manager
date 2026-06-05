from __future__ import annotations

import argparse
import json
from pathlib import Path

from . import __version__
from .core import iter_run_metadata, load_config, run_experiment, write_summary_csv


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="rrm",
        description="Record, inspect, and summarize research experiment runs.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")

    subparsers = parser.add_subparsers(dest="command", required=True)

    run_parser = subparsers.add_parser("run", help="Run an experiment from a TOML config file.")
    run_parser.add_argument("config", type=Path, help="Path to a run config TOML file.")
    run_parser.add_argument("--dry-run", action="store_true", help="Create a run record without executing the command.")

    list_parser = subparsers.add_parser("list", help="List run records in a runs directory.")
    list_parser.add_argument("--runs-dir", type=Path, default=Path("runs"), help="Directory containing run records.")
    list_parser.add_argument("--json", action="store_true", help="Print full metadata as JSON.")

    summary_parser = subparsers.add_parser("summary", help="Write a CSV summary of run records.")
    summary_parser.add_argument("--runs-dir", type=Path, default=Path("runs"), help="Directory containing run records.")
    summary_parser.add_argument("--output", type=Path, default=Path("runs_summary.csv"), help="CSV output path.")

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "run":
        config = load_config(args.config)
        run_dir = run_experiment(config, dry_run=args.dry_run)
        print(f"Created run: {run_dir}")
        return 0

    if args.command == "list":
        runs = iter_run_metadata(args.runs_dir)
        if args.json:
            print(json.dumps(runs, indent=2, sort_keys=True))
            return 0
        for run in runs:
            print(
                f"{run.get('run_id', '')}\t"
                f"{run.get('return_code', '')}\t"
                f"{run.get('elapsed_seconds', '')}s\t"
                f"{run.get('name', '')}"
            )
        return 0

    if args.command == "summary":
        write_summary_csv(args.runs_dir, args.output)
        print(f"Wrote summary: {args.output}")
        return 0

    parser.error("Unknown command")
    return 2

