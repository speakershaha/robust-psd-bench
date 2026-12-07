"""Independently reconstruct the archived exemplar using only NumPy."""

import csv
import json
from pathlib import Path

import numpy as np


def verify_exemplar_spectra(run_dir: Path, cfg_path: Path) -> dict:
    cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    n, width, step = cfg["n"], cfg["window"], cfg["hop"]
    seed, active = cfg["test"]["start"], cfg["active_samples"]
    rng = np.random.Generator(np.random.PCG64(seed))
    background = rng.standard_normal(n)
    samples = rng.standard_normal(active)
    samples = samples * cfg["interference_rms"] / np.sqrt(np.dot(samples, samples) / active)
    taper = 0.5 - 0.5 * np.cos(2 * np.pi * np.arange(width) / width)

    with (run_dir / "records.csv").open(encoding="utf-8", newline="") as file:
        rows = [
            row for row in csv.DictReader(file)
            if row["split"] == "test" and int(row["seed"]) == seed
        ]
    expected = [0, *cfg["known_lengths"], *cfg["unseen_lengths"]]
    if sorted(int(row["length"]) for row in rows) != sorted(expected):
        raise ValueError("Missing, repeated, or unexpected exemplar condition")

    worst_spectrum = worst_metric = 0.0
    with np.load(run_dir / "example_spectra.npz", allow_pickle=False) as saved:
        hz = np.fft.rfftfreq(width, 1 / cfg["fs"])
        np.testing.assert_array_equal(hz, saved["frequency_hz"])
        band = (hz >= cfg["band_hz"][0]) & (hz <= cfg["band_hz"][1])
        for row in rows:
            length = int(row["length"])
            trace = background.copy()
            if length:
                count = active // length
                stride = n // count
                layout = np.random.Generator(np.random.PCG64([seed, length, 987]))
                offsets = layout.integers(0, stride - length + 1, count)
                for index, offset in enumerate(offsets):
                    start = index * stride + offset
                    trace[start:start + length] += samples[index * length:(index + 1) * length]

            spectra = np.asarray([
                np.abs(np.fft.rfft(trace[start:start + width] * taper))**2
                for start in range(0, n - width + 1, step)
            ])
            spectra /= cfg["fs"] * np.dot(taper, taper)
            # Only DC and (for even FFT sizes) Nyquist have no negative-frequency partner.
            spectra[:, 1:(-1 if width % 2 == 0 else None)] *= 2
            count = len(spectra)
            ordered = np.sort(spectra, axis=0)
            upper_rank = count // 2 + 1
            lower_rank = (count + 1) // 2
            upper_mean = sum(1 / j for j in range(count - upper_rank + 1, count + 1))
            lower_mean = sum(1 / j for j in range(count - lower_rank + 1, count + 1))
            median_bias = (lower_mean + upper_mean) / 2
            median = (ordered[lower_rank - 1] + ordered[upper_rank - 1]) / 2
            estimates = {"mean": spectra.mean(axis=0), "median": median / median_bias}
            for method, estimate in estimates.items():
                ref = saved[f"{method}_L{length}"]
                np.testing.assert_allclose(estimate, ref, rtol=1e-11, atol=0)
                worst_spectrum = max(worst_spectrum, float(np.max(abs(estimate / ref - 1))))
                mae = np.abs(10 * np.log10(estimate[band] * cfg["fs"] / 2)).mean()
                delta = abs(mae - float(row[f"{method}_mae_db"]))
                if not delta < 1e-10:
                    raise ValueError(f"Archived MAE differs for {method} Welch at burst length {length}")
                worst_metric = max(worst_metric, float(delta))

    return {
        "seed": seed, "condition_count": len(rows), "methods": ["mean", "median"],
        "max_relative_spectral_difference": worst_spectrum,
        "max_abs_mae_difference_db": worst_metric, "verified": True,
    }
