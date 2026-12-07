"""Overlap-aware averaging and upper-tail contamination corrections."""

import math

import numpy as np
from scipy.special import digamma

from .base import BlindEstimator, OracleEstimator, PSDEstimate
from .periodogram import compute_periodograms
from .welch import median_bias_factor


class MedianMeanWelchEstimator(BlindEstimator):
    def estimate(self, trace, fs, *, nperseg=256, noverlap=128, window="hann"):
        f, p, _ = compute_periodograms(
            trace, fs, nperseg=nperseg, noverlap=noverlap, window=window
        )
        if len(p) < 2:
            raise ValueError("Median-mean requires at least two frames")
        psd = sum(
            len(s) * np.median(s, axis=0) / median_bias_factor(len(s))
            for s in (p[::2], p[1::2])
        ) / len(p)
        return PSDEstimate(f, psd, "median_mean", {})


def quantile_bias_factor(n_clean: int, q: float) -> float:
    """Expected linearly interpolated sample quantile of unit exponentials."""
    if not isinstance(n_clean, (int, np.integer)) or n_clean < 1 or not 0 < q < 1:
        raise ValueError("Expected positive integer n_clean and 0 < q < 1")
    h = (n_clean - 1) * q
    r = math.floor(h) + 1
    expected = digamma(n_clean + 1) - digamma(n_clean - r + 1)
    return float(expected + (h % 1) / max(1, n_clean - r))


def _correct(f, powers, fraction, q, cap, method):
    if not 0 <= fraction <= 1 or not 0 <= cap < 1 - q or not 0 < q < 1:
        raise ValueError("Invalid contamination fraction, quantile or breakdown cap")
    effective = min(fraction, cap)
    clean = max(1, round((1 - effective) * len(powers)))
    quantile = q / (1 - effective)
    bias = quantile_bias_factor(clean, quantile)
    return PSDEstimate(
        f,
        np.quantile(powers, q, axis=0) / bias,
        method,
        {
            "saturated": fraction >= cap,
            "p_eff": effective,
            "n_clean": clean,
            "q_eff": quantile,
            "bias_factor": bias,
            "asymptotic_factor": -math.log1p(-quantile),
        },
    )


class SchwockOracleWelchEstimator(OracleEstimator):
    def __init__(self, q=0.5, max_p=None):
        self.q = q
        self.max_p = 1 - q - 0.02 if max_p is None else max_p

    def estimate_oracle(
        self, trace, fs, oracle, *, nperseg=256, noverlap=128, window="hann"
    ):
        f, p, _ = compute_periodograms(
            trace, fs, nperseg=nperseg, noverlap=noverlap, window=window
        )
        return _correct(
            f,
            p,
            float(oracle["contaminated_fraction"]),
            self.q,
            self.max_p,
            "schwock_oracle",
        )


class BlindMadSchwockWelchEstimator(BlindEstimator):
    def __init__(self, mad_z=2.5, q=0.5, max_p=0.45):
        self.mad_z, self.q, self.max_p = mad_z, q, max_p

    def estimate(self, trace, fs, *, nperseg=256, noverlap=128, window="hann"):
        f, p, energies = compute_periodograms(
            trace,
            fs,
            nperseg=nperseg,
            noverlap=noverlap,
            window=window,
        )
        u = np.log(np.maximum(energies, np.finfo(float).tiny))
        center = np.median(u)
        scale = (center - np.quantile(u, 0.25)) / 0.6745
        flagged = int(np.count_nonzero(u > center + self.mad_z * scale))
        fraction = flagged / len(u)
        result = _correct(f, p, fraction, self.q, self.max_p, "blind_mad")
        result.metadata.update(
            p_hat=fraction, flagged_windows=flagged, total_windows=len(u)
        )
        return result
