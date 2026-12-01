"""Cross-check the stored exemplar with explicit FFTs and order statistics (no SciPy)."""
import argparse
import csv
import json
from pathlib import Path

import numpy as np

parser = argparse.ArgumentParser()
parser.add_argument("run", type=Path)
args = parser.parse_args()
cfg = json.loads(Path("config/pilot.json").read_text(encoding="utf-8"))
n, width, step = cfg["n"], cfg["window"], cfg["hop"]
seed, active = cfg["test"]["start"], cfg["active_samples"]
random = np.random.Generator(np.random.PCG64(seed))
background = random.standard_normal(n)
samples = random.standard_normal(active)
samples = samples * cfg["interference_rms"] / np.sqrt(np.dot(samples, samples) / active)
window = 0.5 - 0.5 * np.cos(2 * np.pi * np.arange(width) / width)
with (args.run / "records.csv").open(encoding="utf-8") as f:
    rows = [r for r in csv.DictReader(f) if r["split"] == "test" and int(r["seed"]) == seed]
worst_spectrum = worst_metric = 0.0
with np.load(args.run / "example_spectra.npz", allow_pickle=False) as saved:
    hz = np.fft.rfftfreq(width, 1 / cfg["fs"])
    np.testing.assert_array_equal(hz, saved["frequency_hz"])
    band = (hz >= cfg["band_hz"][0]) & (hz <= cfg["band_hz"][1])
    for row in rows:
        length = int(row["length"])
        x = background.copy()
        if length:
            count = active // length
            stride = n // count
            rng = np.random.Generator(np.random.PCG64([seed, length, 987]))
            offsets = rng.integers(0, stride - length + 1, count)
            for i, offset in enumerate(offsets):
                start = i * stride + offset
                x[start:start + length] += samples[i * length:(i + 1) * length]
        spectra = np.asarray([np.abs(np.fft.rfft(x[s:s + width] * window))**2
                              for s in range(0, n - width + 1, step)])
        spectra /= cfg["fs"] * np.dot(window, window)
        spectra[:, 1:-1] *= 2
        k = len(spectra)
        assert k % 2 == 1  # odd window count in the registered protocol
        median_bias = sum(1 / j for j in range(k // 2 + 1, k + 1))
        estimates = {"mean": spectra.mean(axis=0),
                     "median": np.sort(spectra, axis=0)[k // 2] / median_bias}
        for method, estimate in estimates.items():
            ref = saved[f"{method}_L{length}"]
            np.testing.assert_allclose(estimate, ref, rtol=1e-11, atol=0)
            worst_spectrum = max(worst_spectrum, float(np.max(abs(estimate / ref - 1))))
            mae = np.abs(10 * np.log10(estimate[band] * cfg["fs"] / 2)).mean()
            delta = abs(mae - float(row[f"{method}_mae_db"]))
            assert delta < 1e-10
            worst_metric = max(worst_metric, float(delta))
assert len(rows) == 1 + len(cfg["known_lengths"]) + len(cfg["unseen_lengths"])
print(json.dumps({"seed": seed, "condition_count": len(rows), "methods": list(estimates),
                  "max_relative_spectral_difference": worst_spectrum,
                  "max_abs_mae_difference_db": worst_metric, "verified": True}, indent=2))
