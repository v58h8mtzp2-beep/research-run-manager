from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

from research_run_manager.core import load_config, run_experiment, write_summary_csv


class ResearchRunManagerTests(unittest.TestCase):
    def test_run_experiment_records_metadata(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            config_path = root / "run.toml"
            python_path = sys.executable.replace("\\", "/")
            config_path.write_text(
                "\n".join(
                    [
                        'name = "unit-test"',
                        f'command = ["{python_path}", "-c", "print(123)"]',
                        'runs_dir = "runs"',
                        'cwd = "."',
                        'tags = ["test"]',
                    ]
                ),
                encoding="utf-8",
            )

            run_dir = run_experiment(load_config(config_path))
            metadata = json.loads((run_dir / "metadata.json").read_text(encoding="utf-8"))

            self.assertEqual(metadata["name"], "unit-test")
            self.assertEqual(metadata["return_code"], 0)
            self.assertIn("123", (run_dir / "stdout.txt").read_text(encoding="utf-8"))

    def test_summary_csv_is_written(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            runs_dir = root / "runs"
            run = runs_dir / "20260101-example"
            run.mkdir(parents=True)
            (run / "metadata.json").write_text(
                json.dumps(
                    {
                        "run_id": "20260101-example",
                        "name": "example",
                        "return_code": 0,
                        "elapsed_seconds": 1.25,
                        "tags": ["a", "b"],
                        "artifacts": [{"path": "out.csv"}],
                    }
                ),
                encoding="utf-8",
            )

            output = root / "summary.csv"
            write_summary_csv(runs_dir, output)

            content = output.read_text(encoding="utf-8")
            self.assertIn("20260101-example", content)
            self.assertIn("a,b", content)


if __name__ == "__main__":
    unittest.main()
