# Research Run Manager

Research Run Manager is a small command-line tool for recording research and simulation runs. It is designed for people who run many scripts, sweeps, notebooks, or external simulators and want a clean record of what was executed, when it ran, how long it took, and which outputs were produced.

The project is intentionally general-purpose. It does not assume a specific scientific field, simulator, or data format.

## Features

- Run commands from simple TOML configuration files
- Capture stdout, stderr, return code, timestamps, and elapsed time
- Save one metadata file per run
- Track generated artifacts with file size and SHA-256 hash
- List previous runs from the terminal
- Export a CSV summary for spreadsheets or lab notes
- Works with only the Python standard library

## Installation

Use Python 3.11 or newer.

```bash
python -m pip install -e .
```

After installation, the `rrm` command is available.

## Quick Start

Create a TOML config:

```toml
name = "hello-world"
command = ["python", "-c", "print('hello experiment')"]
runs_dir = "runs"
cwd = "."
tags = ["example"]
artifacts = ["*.csv", "*.png", "*.txt"]
```

Run it:

```bash
rrm run examples/hello_run.toml
```

List run records:

```bash
rrm list --runs-dir runs
```

Export a CSV summary:

```bash
rrm summary --runs-dir runs --output runs_summary.csv
```

## Why This Exists

Research code often starts as a few scripts and grows into many parameter sweeps, logs, figures, and result files. It is easy to lose track of which command produced which output. Research Run Manager adds a lightweight record-keeping layer without forcing users into a heavyweight workflow system.

## Configuration Reference

| Field | Type | Required | Description |
| --- | --- | --- | --- |
| `name` | string | no | Human-readable run name. Defaults to the config file name. |
| `command` | string or list | yes | Command to execute. Lists avoid shell quoting issues. |
| `runs_dir` | string | no | Directory where run records are stored. Defaults to `runs`. |
| `cwd` | string | no | Working directory for the command. Defaults to the config file directory. |
| `tags` | list of strings | no | Tags for filtering or summaries. |
| `notes` | string | no | Free-form notes stored in metadata. |
| `artifacts` | list of strings | no | Glob patterns for output files to hash and record. |
| `env` | table | no | Extra environment variables for the run. |

## Run Record Layout

Each run creates a folder like:

```text
runs/
  20260605-120000-hello-world/
    metadata.json
    stdout.txt
    stderr.txt
```

`metadata.json` contains the command, timestamps, elapsed time, return code, tags, notes, and artifact hashes.

## Development

Run tests with:

```bash
python -m unittest discover -s tests
```

## License

MIT

