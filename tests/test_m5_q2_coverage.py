import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import yaml
from scipy.signal import get_window, lfilter, periodogram

from robust_psd.coverage import ar2_autocovariance, equivalent_dof, window_convolved_psd


def test_convolution_matches_mean_periodogram():
    # Independent records in batches bound memory and resolve pointwise MC error.
    fs, length = 1024, 256
    w = get_window("hann", length)
    a = [1.0, -1.9 * np.cos(2 * np.pi * 0.2), 0.95**2]
    f, target = window_convolved_psd(ar2_autocovariance(a, 1, length - 1), fs, w)
    rng = np.random.default_rng(9128)
    total = np.zeros_like(target)
    for _ in range(64):
        x = lfilter([1], a, rng.normal(size=(1024, length + 256)))[:, -length:]
        total += periodogram(x, fs=fs, window=w, detrend=False)[1].mean(axis=0)
    err = abs(10 * np.log10(total / 64 / target))
    assert err.max() < 0.08
    assert err[np.argmin(abs(f / fs - 0.2))] < 0.05


def test_white_flat_and_endpoints():
    for length in (63, 64):
        ac = ar2_autocovariance([0, 0], 1, length - 1)
        f, psd = window_convolved_psd(ac, 1024, get_window("hann", length))
        np.testing.assert_allclose(psd, np.where((f == 0) | (f == 512), 1, 2) / 1024)


def test_equivalent_segment_penalty():
    w = get_window("hann", 256)
    independent, half, heavy = [equivalent_dof(13, w, h) for h in (256, 128, 64)]
    assert independent == 13
    assert independent > half > heavy > 1


def test_coverage_cli(tmp_path):
    out = tmp_path / "study"
    plot = tmp_path / "q2.png"
    subprocess.run(
        [
            sys.executable,
            "-m",
            "robust_psd.cli",
            "coverage",
            "configs/m5_q2_smoke.yaml",
            "--output",
            str(out),
            "--plot",
            str(plot),
        ],
        check=True,
    )
    row = json.loads((out / "summary.json").read_text())["ar2_r095"]["overlaps"]["75"]
    assert (
        row["equivalent_dof"]["peak"]["median_width_db"]
        > row["nominal"]["peak"]["median_width_db"]
    )
    assert len(row["empirical_calibrated"]["flat"]["true_per_bin"]) == 26
    assert plot.read_bytes().startswith(b"\x89PNG")


def test_citation_metadata():
    data = yaml.safe_load(Path("CITATION.cff").read_text(encoding="utf-8"))
    assert [data[k] for k in ("cff-version", "title", "version", "license")] == [
        "1.2.0",
        "robust-psd-bench",
        "0.5.0",
        "MIT",
    ]
