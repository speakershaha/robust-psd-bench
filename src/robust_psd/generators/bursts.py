"""Conditional random arrivals and paired Hann-window occupancy controls."""

import numpy as np
from scipy.signal import get_window


def poisson_burst_injection(n, active_samples, length, payload, rng):
    if not 0 < active_samples <= n or length < 1 or active_samples % length:
        raise ValueError("Expected complete bursts fitting the record")
    payload = np.asarray(payload)
    if payload.shape != (active_samples,) or not payload.all():
        raise ValueError("Expected one nonzero value per active sample")
    count = active_samples // length
    # Separators among inactive samples encode a uniform weak gap composition.
    bars = np.sort(rng.choice(n - active_samples + count, count, replace=False))
    starts = bars + np.arange(count) * (length - 1)
    trace = np.zeros(n)
    trace[(starts[:, None] + np.arange(length)).ravel()] = payload
    return trace


def matched_pwin_pair(n, window, hop, target_contaminated_windows, payload, rng):
    """Random contiguous target mask with fixed support in each shared half-frame."""
    frames = 1 + (n - window) // hop
    target = target_contaminated_windows
    if window != 2 * hop or not 2 <= target <= frames:
        raise ValueError("Expected 50% overlap and a feasible integer mask size >= 2")
    first = rng.integers(frames - target + 1)
    # Each shared half covers two adjacent frames. Overlap the last pair for odd targets.
    offsets = np.unique(np.minimum(np.arange(0, target, 2), target - 2))
    chunks = np.array_split(payload, len(offsets))
    concentrated, dispersed = np.zeros(n), np.zeros(n)
    for offset, chunk in zip(offsets, chunks, strict=True):
        size = len(chunk)
        if not 1 <= size <= hop // 2 or not np.all(chunk):
            raise ValueError("Payload must fit both placements and cover every pair")
        # Both layouts use this same waveform. Equalize the energies of its
        # two halves while preserving total energy within each target pair.
        chunk = np.array(chunk, dtype=float, copy=True)
        if size > 1:
            target_norm = np.linalg.norm(chunk) / np.sqrt(2)
            for half in (chunk[: size // 2], chunk[size // 2 :]):
                half *= target_norm / np.linalg.norm(half)
        start = (first + offset + 1) * hop
        # Near one frame's peak / the other's edge, versus split around the crossover.
        concentrated[start + 1 : start + 1 + size] = chunk
        indices = hop // 2 + np.arange(size) - size // 2
        indices += np.where(np.arange(size) < size // 2, -hop // 8, hop // 8)
        dispersed[start + indices] = chunk

    mask = (np.arange(frames) >= first) & (np.arange(frames) < first + target)
    taper = get_window("hann", window)
    for trace in (concentrated, dispersed):
        tapered = np.lib.stride_tricks.sliding_window_view(trace, window)[::hop] * taper
        np.testing.assert_array_equal(tapered.any(axis=1), mask)
        np.testing.assert_allclose(
            trace @ trace, np.dot(payload, payload), rtol=1e-10, atol=0
        )
    return concentrated, dispersed, mask
