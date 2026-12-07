"""One-sided densities and normalized tapered energies for complete real frames."""

import numpy as np
from scipy.fft import rfft, rfftfreq
from scipy.signal import get_window


def compute_periodograms(trace, fs, *, nperseg=256, noverlap=128, window="hann"):
    trace = np.asarray(trace)
    if trace.ndim != 1 or np.iscomplexobj(trace):
        raise ValueError("Expected a one-dimensional real trace")
    if not (0 <= noverlap < nperseg <= trace.size and np.isfinite(fs) and fs > 0):
        raise ValueError("Invalid sampling rate or frame geometry")
    taper = get_window(window, nperseg, fftbins=True)
    frames = np.lib.stride_tricks.sliding_window_view(trace, nperseg)[
        :: nperseg - noverlap
    ]
    tapered = frames * taper
    norm = taper @ taper
    power = abs(rfft(tapered)) ** 2 / (fs * norm)
    power[:, 1 : (nperseg + 1) // 2] *= 2
    return rfftfreq(nperseg, 1 / fs), power, np.sum(tapered**2, axis=1) / norm
