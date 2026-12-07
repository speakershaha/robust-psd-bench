"""Welch estimators with periodic windows and no detrending."""

import numpy as np
from scipy.signal import get_window, welch

from .base import BlindEstimator, PSDEstimate


def median_bias_factor(n_windows: int) -> float:
    """Return the expected sample median of unit-mean exponential draws."""
    if n_windows < 1:
        raise ValueError("n_windows must be positive")
    # The average of the two central order statistics for even counts has
    # the same expectation as the central statistic for one fewer draw.
    even = 2 * np.arange(1, (n_windows - 1) // 2 + 1)
    return float(1 + np.sum(1.0 / (even + 1) - 1.0 / even))


class _WelchEstimator(BlindEstimator):
    method: str

    def estimate(
        self, trace: np.ndarray, fs: float, *,
        nperseg: int = 256, noverlap: int = 128, window: str = "hann",
    ) -> PSDEstimate:
        taper = get_window(window, nperseg, fftbins=True)
        freqs, psd = welch(
            trace, fs=fs, window=taper, nperseg=nperseg, noverlap=noverlap,
            detrend=False, scaling="density", average=self.method,
        )
        return PSDEstimate(freqs, psd, self.method, {
            "nperseg": nperseg, "noverlap": noverlap, "window": window,
        })


class MeanWelchEstimator(_WelchEstimator):
    method = "mean"


class MedianWelchEstimator(_WelchEstimator):
    method = "median"
