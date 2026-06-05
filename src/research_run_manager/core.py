from __future__ import annotations

import csv
import hashlib
import json
import os
import shlex
import subprocess
import time
import tomllib
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class RunConfig:
    name: str
    command: list[str]
    runs_dir: Path
    cwd: Path
    tags: list[str]
    notes: str
    artifacts: list[str]
    env: dict[str, str]


def load_config(path: Path) -> RunConfig:
    with path.open("rb") as handle:
        data = tomllib.load(handle)

    command = data.get("command")
    if isinstance(command, str):
        command_parts = shlex.split(command)
    elif isinstance(command, list) and all(isinstance(item, str) for item in command):
        command_parts = command
    else:
        raise ValueError("'command' must be a string or a list of strings.")

    if not command_parts:
        raise ValueError("'command' cannot be empty.")

    cwd = Path(data.get("cwd", ".")).expanduser()
    if not cwd.is_absolute():
        cwd = (path.parent / cwd).resolve()

    runs_dir = Path(data.get("runs_dir", "runs")).expanduser()
    if not runs_dir.is_absolute():
        runs_dir = (path.parent / runs_dir).resolve()

    tags = data.get("tags", [])
    if not isinstance(tags, list) or not all(isinstance(tag, str) for tag in tags):
        raise ValueError("'tags' must be a list of strings.")

    artifacts = data.get("artifacts", [])
    if not isinstance(artifacts, list) or not all(isinstance(item, str) for item in artifacts):
        raise ValueError("'artifacts' must be a list of paths or glob patterns.")

    env = data.get("env", {})
    if not isinstance(env, dict) or not all(isinstance(k, str) and isinstance(v, str) for k, v in env.items()):
        raise ValueError("'env' must be a string-to-string mapping.")

    return RunConfig(
        name=str(data.get("name", path.stem)),
        command=command_parts,
        runs_dir=runs_dir,
        cwd=cwd,
        tags=tags,
        notes=str(data.get("notes", "")),
        artifacts=artifacts,
        env=env,
    )


def create_run_id(name: str) -> str:
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    safe_name = "".join(ch if ch.isalnum() or ch in "-_" else "-" for ch in name.lower()).strip("-")
    return f"{timestamp}-{safe_name or 'run'}"


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def collect_artifacts(cwd: Path, patterns: list[str]) -> list[dict[str, Any]]:
    collected: list[dict[str, Any]] = []
    for pattern in patterns:
        matches = sorted(cwd.glob(pattern))
        for match in matches:
            if match.is_file():
                collected.append(
                    {
                        "path": str(match.relative_to(cwd)),
                        "bytes": match.stat().st_size,
                        "sha256": file_sha256(match),
                    }
                )
    return collected


def run_experiment(config: RunConfig, dry_run: bool = False) -> Path:
    run_id = create_run_id(config.name)
    run_dir = config.runs_dir / run_id
    run_dir.mkdir(parents=True, exist_ok=False)

    started_at = datetime.now(timezone.utc)
    metadata: dict[str, Any] = {
        "run_id": run_id,
        "name": config.name,
        "command": config.command,
        "cwd": str(config.cwd),
        "tags": config.tags,
        "notes": config.notes,
        "started_at": started_at.isoformat(),
        "dry_run": dry_run,
    }

    stdout_path = run_dir / "stdout.txt"
    stderr_path = run_dir / "stderr.txt"

    if dry_run:
        stdout_path.write_text("", encoding="utf-8")
        stderr_path.write_text("", encoding="utf-8")
        return_code = 0
        elapsed_seconds = 0.0
    else:
        env = os.environ.copy()
        env.update(config.env)
        start = time.perf_counter()
        completed = subprocess.run(
            config.command,
            cwd=config.cwd,
            env=env,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        elapsed_seconds = time.perf_counter() - start
        stdout_path.write_text(completed.stdout, encoding="utf-8", errors="replace")
        stderr_path.write_text(completed.stderr, encoding="utf-8", errors="replace")
        return_code = completed.returncode

    finished_at = datetime.now(timezone.utc)
    metadata.update(
        {
            "finished_at": finished_at.isoformat(),
            "elapsed_seconds": round(elapsed_seconds, 6),
            "return_code": return_code,
            "artifacts": collect_artifacts(config.cwd, config.artifacts),
        }
    )

    (run_dir / "metadata.json").write_text(
        json.dumps(metadata, indent=2, sort_keys=True),
        encoding="utf-8",
    )
    return run_dir


def iter_run_metadata(runs_dir: Path) -> list[dict[str, Any]]:
    metadata_files = sorted(runs_dir.glob("*/metadata.json"))
    runs: list[dict[str, Any]] = []
    for metadata_file in metadata_files:
        try:
            runs.append(json.loads(metadata_file.read_text(encoding="utf-8")))
        except json.JSONDecodeError:
            continue
    return runs


def write_summary_csv(runs_dir: Path, output: Path) -> None:
    rows = iter_run_metadata(runs_dir)
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=[
                "run_id",
                "name",
                "started_at",
                "elapsed_seconds",
                "return_code",
                "tags",
                "artifact_count",
            ],
        )
        writer.writeheader()
        for row in rows:
            writer.writerow(
                {
                    "run_id": row.get("run_id", ""),
                    "name": row.get("name", ""),
                    "started_at": row.get("started_at", ""),
                    "elapsed_seconds": row.get("elapsed_seconds", ""),
                    "return_code": row.get("return_code", ""),
                    "tags": ",".join(row.get("tags", [])),
                    "artifact_count": len(row.get("artifacts", [])),
                }
            )

