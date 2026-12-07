"""Numerical and information-boundary regressions for the five estimators."""

import inspect

import numpy as np
import pytest
from scipy.signal import get_window, welch

from robust_psd.estimators import (
    BlindEstimator,
    BlindMadSchwockWelchEstimator,
    MedianMeanWelchEstimator,
    MedianWelchEstimator,
    OracleEstimator,
    SchwockOracleWelchEstimator,
    quantile_bias_factor,
)
from robust_psd.estimators.periodogram import compute_periodograms
from robust_psd.estimators.welch import median_bias_factor
from robust_psd.generators.signals import generate_white_paired_record
from robust_psd.metrics.spectral import band_error_db


@pytest.mark.parametrize(
    "width,overlap,window", [(256, 128, "hann"), (255, 17, "hamming")]
)
def test_periodograms(width, overlap, window):
    x = np.random.default_rng(101).normal(size=8192)
    f, p, e = compute_periodograms(
        x, 1024, nperseg=width, noverlap=overlap, window=window
    )
    np.testing.assert_allclose(p.sum(axis=1) * 1024 / width, e, rtol=1e-12)
    for method, reduced in [
        ("mean", p.mean(axis=0)),
        ("median", np.median(p, axis=0) / median_bias_factor(len(p))),
    ]:
        ref_f, ref = welch(
            x,
            fs=1024,
            window=get_window(window, width),
            nperseg=width,
            noverlap=overlap,
            detrend=False,
            scaling="density",
            average=method,
        )
        np.testing.assert_array_equal(f, ref_f)
        np.testing.assert_allclose(reduced, ref, rtol=1e-12, atol=0)


def test_median_mean():
    estimator = MedianMeanWelchEstimator()
    rng = np.random.default_rng(1)
    clean, contaminated = [], []
    for _ in range(32):
        x = rng.normal(size=8192)
        clean.append(estimator.estimate(x, 1024).psd[1:-1].mean())
        x[4096:4352] += rng.normal(size=256) * 100
        contaminated.append(estimator.estimate(x, 1024).psd[1:-1].mean())
    assert abs(np.mean(clean) * 512 - 1) < 0.03
    assert abs(np.mean(contaminated) * 512 - 1) < 0.15
    with pytest.raises(ValueError):
        estimator.estimate(x[:256], 1024)


@pytest.mark.parametrize("n,q", [(1, 0.5), (8, 0.7), (31, 0.35)])
def test_quantile_expectation(n, q):
    draws = np.random.default_rng(11).exponential(size=(40000, n))
    assert quantile_bias_factor(n, q) == pytest.approx(
        np.quantile(draws, q, axis=1).mean(), abs=0.015
    )
    assert quantile_bias_factor(1000000, q) == pytest.approx(-np.log1p(-q), abs=0.00001)


def test_oracle(monkeypatch):
    rng = np.random.default_rng(7)
    powers = rng.exponential(size=(100, 1024))
    powers[:30] += 100
    monkeypatch.setattr(
        "robust_psd.estimators.baselines.compute_periodograms",
        lambda *args, **kwargs: (np.arange(1024), powers, np.ones(100)),
    )
    estimator = SchwockOracleWelchEstimator()
    assert isinstance(estimator, OracleEstimator)

    def estimate(p):
        return estimator.estimate_oracle([], 1, {"contaminated_fraction": p})

    assert abs(estimate(0.30).psd.mean() - 1) < 0.05 * abs(estimate(0).psd.mean() - 1)
    for p in (0.48, 0.50, 1):
        result = estimate(p)
        assert result.metadata["saturated"] and np.isfinite(result.psd).all()


def test_blind_boundary_and_moderate_bursts():
    blind = BlindMadSchwockWelchEstimator()
    assert isinstance(blind, BlindEstimator)
    assert list(inspect.signature(blind.estimate).parameters) == [
        "trace",
        "fs",
        "nperseg",
        "noverlap",
        "window",
    ]
    cfg = {"n": 8192, "active_samples": 256, "interference_rms": 8}
    flags, gaps = [], {16: [], 32: []}
    for seed in range(32):
        for length, trace, _ in generate_white_paired_record(cfg, seed, [16, 32]):
            result = blind.estimate(trace, 1024)
            if length == 0:
                flags.append(result.metadata["p_hat"])
                continue
            median = MedianWelchEstimator().estimate(trace, 1024)
            errors = [
                band_error_db(r.freqs, r.psd, 2 / 1024, (64, 448))[0]
                for r in (median, result)
            ]
            gaps[length].append(errors[0] - errors[1])
    assert np.mean(flags) < 0.03
    assert min(np.mean(gap) for gap in gaps.values()) > 0.2
