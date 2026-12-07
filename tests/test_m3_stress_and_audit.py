import inspect
import json
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest
from scipy.signal import get_window, welch

from robust_psd.estimators import BlindEstimator, UTOSFWelchEstimator
from robust_psd.estimators.utosf import tlosf_psd
from robust_psd.generators.bursts import matched_pwin_pair, poisson_burst_injection
from robust_psd.generators.colored import (
    ar2_analytical_psd,
    generate_ar2_background,
    generate_pink_background,
    pink_analytical_psd,
)
from robust_psd.stress import _background, _payload, _record

ROOT = Path(__file__).resolve().parents[1]


def cli(*args):
    return subprocess.run(
        [sys.executable, "-m", "robust_psd.cli", *args],
        text=True,
        capture_output=True,
        check=False,
    )


@pytest.mark.parametrize("color", ["ar2", "pink"])
def test_colored_density(color):
    rng = np.random.default_rng(531)
    if color == "ar2":
        signal, _ = generate_ar2_background(262144, 1024, rng)
        model = ar2_analytical_psd
    else:
        signal = generate_pink_background(262144, 1024, rng)
        model = pink_analytical_psd
    f, psd = welch(signal, fs=1024, nperseg=256, detrend=False)
    band = (f >= 64) & (f <= 448)
    assert np.abs(10 * np.log10(psd[band] / model(f, 1024)[band])).mean() < 0.25
    assert model(np.array([0]), 1024)[0] * 2 == pytest.approx(
        model(np.array([1e-8]), 1024)[0]
    )
    assert model(np.array([512]), 1024)[0] * 2 == pytest.approx(
        model(np.array([512 - 1e-8]), 1024)[0]
    )


def test_tlosf_moments():
    p = np.random.default_rng(61).exponential(size=(25, 40000))
    for m in (1, 6, 15, 25):
        est = tlosf_psd(p, m)
        assert est.mean() == pytest.approx(1, abs=0.015)
        assert est.var() == pytest.approx(1 / m, rel=0.035)
    np.testing.assert_array_equal(tlosf_psd(p, 25), p.mean(axis=0))


def test_blind_rank_performance():
    est = UTOSFWelchEstimator()
    assert isinstance(est, BlindEstimator)
    assert inspect.signature(est.estimate).parameters.keys() == inspect.signature(
        BlindEstimator.estimate
    ).parameters.keys() - {"self"}
    clean, heavy = [], []
    for seed in range(24):
        rng = np.random.default_rng(550000 + seed)
        bg = _background("white", rng)
        inj = poisson_burst_injection(8192, 512, 8, _payload(512, 31.623, rng), rng)
        for trace, rows in [(inj, heavy), (np.zeros(8192), clean)]:
            rows.append(_record(bg, trace, ("median", "utosf"), 0.25))
    assert abs(np.mean([r["utosf_signed"] for r in clean])) <= 0.30
    for rows in (clean, heavy):
        assert np.mean([r["utosf"] - r["median"] for r in rows]) < -0.1
    a, b = (est.estimate(scale * bg[0], 1024) for scale in (1, 7))
    np.testing.assert_allclose(a.psd * 49, b.psd)
    np.testing.assert_allclose(
        a.metadata["rank_weights_mean"], b.metadata["rank_weights_mean"]
    )


def test_layout_invariants():
    rng = np.random.default_rng(571)
    payload = rng.normal(size=256)
    for length in (1, 4, 256):
        trace = poisson_burst_injection(8192, 256, length, payload, rng)
        np.testing.assert_array_equal(trace[trace != 0], payload)
        assert trace @ trace == pytest.approx(payload @ payload, rel=1e-10)
    for target in (16, 25):
        a, b, mask = matched_pwin_pair(8192, 256, 128, target, payload, rng)
        assert mask.sum() == target
        assert not np.array_equal(a, b)
        for trace in (a, b):
            frames = np.lib.stride_tricks.sliding_window_view(trace, 256)[::128]
            np.testing.assert_array_equal(
                (frames * get_window("hann", 256)).any(axis=1), mask
            )
            assert trace @ trace == pytest.approx(payload @ payload, rel=1e-10)


def test_stress_cli(tmp_path):
    out = tmp_path / "stress"
    run = cli("stress", ROOT / "configs/m3_smoke.yaml", "--output", out)
    assert run.returncode == 0, run.stderr
    summary = json.loads((out / "summary.json").read_text())
    assert set(summary) == {"matrix", "phase", "paired"}
    assert len(summary["matrix"]) == 6


def test_audit_cli(tmp_path):
    manifest = Path("configs/report_claims.yaml")
    assert cli("audit", ROOT / manifest).returncode == 0
    for name in ("results", "docs", "configs"):
        shutil.copytree(ROOT / name, tmp_path / name)
    shutil.copyfile(ROOT / "README.md", tmp_path / "README.md")
    report = tmp_path / "docs/REPORT.md"
    report.write_text(
        report.read_text(encoding="utf-8").replace("3.8823", "8.8823"), encoding="utf-8"
    )
    result = cli("audit", tmp_path / manifest)
    assert result.returncode == 1
    assert json.loads(result.stdout)["failures"][0]["id"] == "pilot_gap"
