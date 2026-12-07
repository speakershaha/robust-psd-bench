"""All waveforms in these tests are generated offline fixtures."""

import hashlib
import json
from pathlib import Path

import numpy as np
import pytest
import yaml
from scipy.io import wavfile

from robust_psd.cli import main
from robust_psd.real_data import load_recording

ROOT = Path(__file__).resolve().parents[1]


def test_offline_pipeline(tmp_path):
    rng = np.random.default_rng(91)
    half = rng.integers(-100, 101, 4096, dtype=np.int16)
    x = np.tile(np.concatenate([half, 2 * half]), 2)
    fs = 1000
    rows = []
    for name, fmt, site in [
        ("first", "wav", "A"),
        ("second", "geocsv", "A"),
        ("third", "wav", "B"),
    ]:
        path = tmp_path / f"{name}.{fmt}"
        if fmt == "wav":
            wavfile.write(path, fs, x)
        else:
            times = np.datetime64("2020-01-01T00:00:00.000") + np.arange(len(x))
            path.write_text(
                "# sample_rate_hz: 1000\n# delimiter: |\nTime|Sample\n"
                + "".join(f"{t}Z|{v}\n" for t, v in zip(times, x, strict=True))
            )
        data = path.read_bytes()
        rows.append(
            {
                "id": name,
                "fs_hz": fs,
                "format": fmt,
                "station_or_site": site,
                "session_group": name,
                "bytes": len(data),
                "sha256": hashlib.sha256(data).hexdigest(),
            }
        )
    manifest = tmp_path / "manifest.yaml"
    manifest.write_text(yaml.safe_dump({"recordings": rows}))
    config = tmp_path / "test.yaml"
    config.write_text(
        "manifest: manifest.yaml\nrecord_length: 4096\nlengths: [0,16]\nseed: 1\nbootstrap_draws: 100\n"
    )
    plot = tmp_path / "test.png"
    assert (
        main(
            [
                "real",
                str(config),
                "--data-dir",
                str(tmp_path),
                "--output",
                str(tmp_path),
                "--plot",
                str(plot),
            ]
        )
        == 0
    )
    assert plot.read_bytes().startswith(b"\x89PNG")
    run, provenance, summary = [
        json.loads((tmp_path / f"{s}.json").read_bytes())
        for s in ("run", "provenance", "summary")
    ]
    assert run["sites"] == 2 and run["pairs"] == 6
    assert {r["session_group"] for r in provenance["pairs"]} == {
        "first",
        "second",
        "third",
    }
    assert summary["paired"]["lengths"]["0"]["mean"]["mae_db"] == 0
    for actual in (
        summary["natural_drift_db"],
        summary["adjacent"]["lengths"]["0"]["mean"]["mae_db"],
    ):
        assert actual == pytest.approx(20 * np.log10(2))
    assert provenance["pairs"][0]["injection"]["16"][
        "active_rms_inr_db"
    ] == pytest.approx(20)
    (tmp_path / "first.wav").write_bytes(b"tampered")
    with pytest.raises(ValueError, match="SHA-256"):
        load_recording(tmp_path, rows[0])


def test_published_manifest_snapshot():
    manifest = yaml.safe_load((ROOT / "configs/real_data_manifest.yaml").read_bytes())
    saved = json.loads((ROOT / "results/real-v0.4/provenance.json").read_bytes())
    assert saved["manifest"] == manifest
    assert len({r["station_or_site"] for r in manifest["recordings"]}) >= 6
