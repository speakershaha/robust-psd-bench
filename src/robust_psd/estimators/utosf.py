"""Type-II censored exponential means and a blind two-rate spacing model."""

import numpy as np
from scipy.special import digamma, softmax

from .base import BlindEstimator, PSDEstimate
from .periodogram import compute_periodograms


def tlosf_psd(periodograms: np.ndarray, rank_m: int) -> np.ndarray:
    powers = np.asarray(periodograms)
    if (
        powers.ndim != 2
        or not isinstance(rank_m, (int, np.integer))
        or not 1 <= rank_m <= len(powers)
    ):
        raise ValueError("Expected K by F periodograms and an integer rank in [1,K]")
    if rank_m == len(powers):
        return powers.mean(axis=0)
    ordered = np.sort(powers, axis=0)
    return (
        ordered[:rank_m].sum(axis=0) + (len(powers) - rank_m) * ordered[rank_m - 1]
    ) / rank_m


class UTOSFWelchEstimator(BlindEstimator):
    def estimate(self, trace, fs, *, nperseg=256, noverlap=128, window="hann"):
        f, p, _ = compute_periodograms(
            trace, fs, nperseg=nperseg, noverlap=noverlap, window=window
        )
        k = len(p)
        ranks = np.unique(
            np.clip(
                np.rint(k * np.array([0.25, 0.35, 0.50, 0.65, 0.80, 1.0])), min(2, k), k
            ).astype(int)
        )
        ordered = np.sort(p, axis=0)
        spacings = np.diff(ordered, axis=0, prepend=0) * np.arange(k, 0, -1)[:, None]
        cumulative = spacings.cumsum(axis=0)
        means = cumulative[ranks - 1] / ranks[:, None]
        scores = np.zeros(len(ranks))
        interior = (f > 0) & (f < fs / 2) & (cumulative[-1] > 0)
        if interior.any():
            # Gamma block means: E log(mean/theta) = psi(count)-log(count).
            # Pool corrected log ratios before evaluating the two-rate profile likelihood.
            tiny = np.finfo(float).tiny
            bins = min(
                16, interior.sum()
            )  # conservative composite-likelihood replication
            for j, m in enumerate(ranks[:-1]):
                tail = spacings[m:, interior].mean(axis=0)
                ratio = (
                    np.log(np.maximum(tail, tiny))
                    - np.log(np.maximum(means[j, interior], tiny))
                ).mean()
                ratio += digamma(m) - np.log(m) - digamma(k - m) + np.log(k - m)
                excess = max(0.0, ratio)
                gain = (
                    k * np.logaddexp(np.log(m / k), np.log((k - m) / k) + excess)
                    - (k - m) * excess
                )
                scores[j] = bins * gain - np.log(k * bins) - np.log(len(ranks))
        weights = softmax(scores)
        return PSDEstimate(
            f,
            weights @ means,
            "utosf",
            {
                "effective_rank_mean": float(weights @ ranks),
                "ranks": ranks.tolist(),
                "rank_weights_mean": weights.tolist(),
            },
        )
