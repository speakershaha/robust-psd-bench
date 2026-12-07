"""Round-1 invariants and equivalence against the frozen benchmark archive."""

import inspect
import json
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest
from scipy.signal import get_window, welch

from robust_psd.estimators.base import BlindEstimator
from robust_psd.estimators.welch import (
    MeanWelchEstimator,
    MedianWelchEstimator,
    median_bias_factor,
)
from robust_psd.generators.signals import (
    check_pilot_config,
    generate_white_paired_record,
    seed_range,
)
from robust_psd.runner import run_round01_pilot

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "configs/round01_pilot.json"
ARCHIVE = ROOT / "results/pilot-01"
TOL = 1e-12


def _read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def _assert_json_close(actual, expected):
    assert type(actual) is type(expected)
    if isinstance(expected, dict):
        assert actual.keys() == expected.keys()
        for key in expected:
            _assert_json_close(actual[key], expected[key])
    elif isinstance(expected, list):
        assert len(actual) == len(expected)
        for left, right in zip(actual, expected):
            _assert_json_close(left, right)
    elif isinstance(expected, float):
        assert actual == pytest.approx(expected, abs=TOL, rel=0)
    else:
        assert actual == expected


@pytest.mark.parametrize("n_windows", [1, 2, 3, 4, 62, 63])
def test_median_bias_matches_scipy_on_white_noise(n_windows):
    width, overlap, fs = 256, 128, 1024.0
    hop = width - overlap
    trace = np.random.default_rng(4321).normal(size=width + (n_windows - 1) * hop)
    hann = get_window("hann", width, fftbins=True)
    kwargs = {"fs": fs, "window": hann, "nperseg": width, "detrend": False, "scaling": "density"}
    frames = np.lib.stride_tricks.sliding_window_view(trace, width)[::hop]
    freqs, periodograms = welch(frames, noverlap=0, **kwargs)
    reference_freqs, reference = welch(trace, noverlap=overlap, average="median", **kwargs)
    estimate = MedianWelchEstimator().estimate(trace, fs)
    np.testing.assert_array_equal(freqs, reference_freqs)
    np.testing.assert_array_equal(estimate.freqs, reference_freqs)
    np.testing.assert_allclose(estimate.psd, reference, rtol=1e-14, atol=0)
    corrected = np.median(periodograms, axis=0) / median_bias_factor(n_windows)
    np.testing.assert_allclose(corrected, reference, rtol=1e-14, atol=0)


def test_parseval_and_matched_injection_energy():
    cfg = _read_json(CONFIG)
    lengths = cfg["known_lengths"] + cfg["unseen_lengths"]
    records = {
        length: (trace, injection)
        for length, trace, injection in generate_white_paired_record(cfg, cfg["test"]["start"], lengths)
    }
    clean, zero = records[0]
    assert np.count_nonzero(zero) == 0
    expected_energy = cfg["active_samples"] * cfg["interference_rms"]**2
    for length in lengths:
        trace, injection = records[length]
        np.testing.assert_array_equal(trace, clean + injection)
        assert np.count_nonzero(injection) == cfg["active_samples"]
        energy = injection @ injection
        assert energy == pytest.approx(expected_energy, rel=TOL)
        estimate = MeanWelchEstimator().estimate(
            injection, cfg["fs"], nperseg=cfg["n"], noverlap=0, window="boxcar",
        )
        df = estimate.freqs[1] - estimate.freqs[0]
        assert estimate.psd.sum() * df * cfg["n"] == pytest.approx(energy, rel=TOL)


def test_seed_splits_are_disjoint():
    cfg = _read_json(CONFIG)
    check_pilot_config(cfg)
    splits = [set(seed_range(cfg[split])) for split in ("train", "validation", "test")]
    assert len(set.union(*splits)) == sum(map(len, splits))
    cfg["test"]["start"] = cfg["train"]["start"]
    with pytest.raises(ValueError, match="Split seed collision"):
        check_pilot_config(cfg)


@pytest.mark.parametrize("estimator", [BlindEstimator, MeanWelchEstimator(), MedianWelchEstimator()])
def test_blind_estimator_signature(estimator):
    parameters = inspect.signature(estimator.estimate).parameters
    assert not {"injection", "oracle", "truth"} & parameters.keys()
    assert [name for name in parameters if name != "self"] == [
        "trace", "fs", "nperseg", "noverlap", "window",
    ]


@pytest.mark.parametrize("command", ["analyze", "verify"])
def test_archive_cli(command):
    exe = "rpsd.exe" if sys.platform == "win32" else "rpsd"
    python_dir = Path(sys.executable).parent
    candidates = (python_dir / exe, python_dir / "Scripts" / exe)
    script = next((path for path in candidates if path.is_file()), None)
    if script is None:
        script = shutil.which("rpsd")
    assert script is not None, "The installed rpsd console script could not be found"
    result = subprocess.run(
        [str(script), command, "results/pilot-01"],
        cwd=ROOT, check=True, capture_output=True, text=True,
    )
    report = json.loads(result.stdout)
    if command == "analyze":
        _assert_json_close(report, _read_json(ARCHIVE / "summary.json"))
    else:
        assert report["verified"]
        assert report["max_relative_spectral_difference"] < TOL


def test_pilot_replay_matches_archived_summary_and_model(tmp_path):
    output = tmp_path / "pilot"
    run_round01_pilot(CONFIG, output)
    assert _read_json(output / "run.json")["status"] == "done"
    for artifact in ("summary.json", "locked_model.json"):
        _assert_json_close(_read_json(output / artifact), _read_json(ARCHIVE / artifact))
