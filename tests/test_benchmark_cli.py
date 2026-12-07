import csv
import json
import subprocess
import sys
from pathlib import Path


def test_benchmark_cli(tmp_path):
    out = tmp_path / "run"
    png = tmp_path / "fig.png"
    root = Path(__file__).resolve().parents[1]
    subprocess.run(
        [
            sys.executable,
            "-m",
            "robust_psd.cli",
            "bench",
            "configs/smoke.yaml",
            "--output",
            str(out),
            "--plot",
            str(png),
        ],
        cwd=root,
        check=True,
    )
    summary = json.loads((out / "summary.json").read_text())
    assert summary["test_count"] == 8
    assert len(summary["estimators"]) == 5
    assert [r["length"] for r in summary["test_conditions"]] == [0, 1, 16, 256]
    assert json.loads((out / "run.json").read_text())["status"] == "done"
    with (out / "records.csv").open() as f:
        assert sum(r["split"] == "test" for r in csv.DictReader(f)) == 32
    assert png.read_bytes().startswith(b"\x89PNG\r\n\x1a\n")
