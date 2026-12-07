"""Zero-shot comparison using non-overlapping pairs of observed sensor records."""

import hashlib
import io
import platform
from collections import defaultdict
from pathlib import Path

import numpy as np
import scipy
import yaml
from scipy.io import wavfile

from .estimators import ESTIMATOR_REGISTRY
from .generators.bursts import poisson_burst_injection
from .metrics.spectral import band_error_db
from .runner import _save_json
from .stress import HOP, METHODS, TAPER, WIDTH

REFS = ("paired", "adjacent")


def recording_path(directory, entry):
    name = f"{entry['id']}.{entry['format']}"
    if Path(name).name != name or entry["format"] not in ("wav", "geocsv"):
        raise ValueError("Invalid recording filename or format")
    return directory / name


def verify_bytes(entry, data):
    if (
        hashlib.sha256(data).hexdigest() != entry["sha256"]
        or len(data) != entry["bytes"]
    ):
        raise ValueError(f"SHA-256 or size mismatch for {entry['id']}")


def load_recording(directory, entry):
    data = recording_path(directory, entry).read_bytes()
    verify_bytes(entry, data)
    fs = entry["fs_hz"]
    if entry["format"] == "wav":
        rate, x = wavfile.read(io.BytesIO(data))
        if rate != fs:
            raise ValueError("WAV rate differs from manifest")
    else:
        lines = data.decode().splitlines()
        metadata = dict(
            line[1:].strip().split(": ", 1)
            for line in lines
            if line.startswith("#") and ": " in line
        )
        if float(metadata["sample_rate_hz"]) != fs:
            raise ValueError("GeoCSV rate differs from manifest")
        rows = [
            line.split(metadata["delimiter"])
            for line in lines
            if line and line[0] != "#"
        ]
        times = np.array(
            [r[0].removesuffix("Z") for r in rows[1:]], dtype="datetime64[us]"
        )
        if not np.allclose(np.diff(times).astype(float), 1e6 / fs, atol=1):
            raise ValueError("Discontinuous GeoCSV samples")
        x = np.array([float(r[-1]) for r in rows[1:]])
    if x.ndim != 1 or not np.isfinite(x).all():
        raise ValueError("Expected finite mono samples")
    x = x.astype(np.float64)
    return x - x.mean()


def band_rms(trace, fs, band):
    freq = np.fft.rfftfreq(len(trace), 1 / fs)
    spectrum = np.fft.rfft(trace)
    spectrum[(freq < band[0]) | (freq > band[1])] = 0
    return np.sqrt(np.mean(np.fft.irfft(spectrum, n=len(trace)) ** 2))


def score_pair(clean, adjacent, fs, lengths, seed):
    n = len(clean)
    band = (fs / 16, fs * 7 / 16)
    rms = band_rms(clean, fs, band)
    estimates = {name: ESTIMATOR_REGISTRY[name]() for name in METHODS}
    references = [estimates["mean"].estimate(x, fs).psd for x in (clean, adjacent)]
    freq = np.fft.rfftfreq(WIDTH, 1 / fs)
    drift = band_error_db(freq, *references, band)[0]
    active = n // 32
    payload = np.random.default_rng(seed).normal(size=active)
    payload *= 10 * rms / np.sqrt(np.mean(payload**2))
    scores = np.empty((2, len(lengths), len(METHODS)))
    calibration = {}
    for j, length in enumerate(lengths):
        inj = np.zeros(n)
        if length:
            inj = poisson_burst_injection(
                n, active, length, payload, np.random.default_rng([*seed, length])
            )
            calibration[str(length)] = {
                "active_rms_inr_db": 20
                * np.log10(np.sqrt(np.mean(inj[inj != 0] ** 2)) / rms),
                "whole_record_inband_inr_db": 20
                * np.log10(band_rms(inj, fs, band) / rms),
            }
        frames = np.lib.stride_tricks.sliding_window_view(inj, WIDTH)[::HOP]
        energy = ((frames * TAPER) ** 2).sum(axis=1) / (TAPER @ TAPER)
        oracle = {"contaminated_fraction": np.mean(energy > 0.25 * clean.var())}
        trace = clean + inj
        for k, (method, estimator) in enumerate(estimates.items()):
            result = (
                estimator.estimate_oracle(trace, fs, oracle)
                if method == "schwock_oracle"
                else estimator.estimate(trace, fs)
            )
            for i, ref in enumerate(references):
                scores[i, j, k] = band_error_db(freq, result.psd, ref, band)[0]
    return scores, {
        "natural_drift_db": drift,
        "background_band_rms": rms,
        "injection": calibration,
    }


def summarize(samples, draws):
    """Each row is a station average, with identical draws for paired differences."""
    values = dict(zip(METHODS, samples.T, strict=True))
    for method in ("blind_mad", "utosf"):
        values[method + "_minus_median"] = values[method] - values["median"]
    return {
        key: {
            "mae_db" if key in METHODS else "delta_db": float(v.mean()),
            "ci95": np.quantile(v[draws].mean(axis=1), [0.025, 0.975]).tolist(),
        }
        for key, v in values.items()
    }


def run_real(config, directory, output, plot=None):
    cfg = yaml.safe_load(config.read_bytes())
    manifest = yaml.safe_load((config.parent / cfg["manifest"]).read_bytes())
    n, lengths = cfg["record_length"], cfg["lengths"]
    if n < 4096 or n % 32 or any(v < 0 or (v and (n // 32) % v) for v in lengths):
        raise ValueError("Incompatible record and burst lengths")
    groups = defaultdict(list)
    records = []
    screens = {}
    drifts = defaultdict(list)
    for i, entry in enumerate(manifest["recordings"]):
        x = load_recording(directory, entry)
        site = entry["station_or_site"]
        accepted = 0
        skipped = []
        for j in range(len(x) // (2 * n)):
            clean, adj = x[2 * n * j : 2 * n * (j + 1)].reshape(2, n)
            if min(clean.std(), adj.std()) == 0:
                skipped.append(j)
                continue
            scores, details = score_pair(
                clean, adj, entry["fs_hz"], lengths, [cfg["seed"], i, j]
            )
            groups[site].append(scores)
            drifts[site].append(details["natural_drift_db"])
            records.append(
                dict(
                    id=entry["id"],
                    station=site,
                    session_group=entry["session_group"],
                    start_sample=2 * n * j,
                    **details,
                )
            )
            accepted += 1
        if not accepted:
            raise ValueError(f"No usable adjacent pair in {entry['id']}")
        screens[entry["id"]] = {
            "accepted_pairs": accepted,
            "skipped_flat_pairs": skipped,
            "trailing_samples": len(x) % (2 * n),
        }
    stations = {s: np.mean(v, axis=0) for s, v in groups.items()}
    matrix = np.stack(list(stations.values()))
    count = len(matrix)
    draws = np.random.default_rng([cfg["seed"], 19]).integers(
        count, size=(cfg["bootstrap_draws"], count)
    )
    drift = float(np.mean([np.mean(v) for v in drifts.values()]))
    summary = {"natural_drift_db": drift}
    for i, ref in enumerate(REFS):
        summary[ref] = {
            "overall": summarize(matrix[:, i].mean(axis=1), draws),
            "lengths": {
                str(v): summarize(matrix[:, i, j], draws) for j, v in enumerate(lengths)
            },
        }
    output.mkdir(parents=True, exist_ok=True)
    _save_json(output / "summary.json", summary)
    _save_json(
        output / "provenance.json",
        {
            "manifest": manifest,
            "pairs": records,
            "recording_screens": screens,
            "methods": METHODS,
            "lengths": lengths,
            "natural_drift_db": drift,
            "stations": {
                s: {
                    "natural_drift_db": np.mean(drifts[s]),
                    "paired": v[0].tolist(),
                    "adjacent": v[1].tolist(),
                }
                for s, v in stations.items()
            },
        },
    )
    _save_json(
        output / "run.json",
        {
            "config": cfg,
            "python": platform.python_version(),
            "numpy": np.__version__,
            "scipy": scipy.__version__,
            "pairs": len(records),
            "sites": count,
            "bootstrap_unit": "station",
            "aggregation": "equal pairs within site, equal sites and lengths",
        },
    )
    if plot:
        plot_real(summary, stations, lengths, plot)
    return summary


def plot_real(summary, stations, lengths, path):
    from matplotlib.figure import Figure

    fig = Figure(figsize=(12, 5), layout="constrained")
    ax, bx = fig.subplots(1, 2)
    for name in METHODS:
        ax.plot(
            range(len(lengths)),
            [summary["paired"]["lengths"][str(v)][name]["mae_db"] for v in lengths],
            marker="o",
            label=name.replace("_", " "),
        )
    ax.axhline(
        summary["natural_drift_db"], ls="--", color="0.35", label="Natural drift"
    )
    ax.set(
        xticks=range(len(lengths)),
        xticklabels=lengths,
        xlabel="Burst length (samples)",
        ylabel="Band MAE (dB)",
        title="Paired clean-record reference",
    )
    ax.legend(fontsize=8, ncol=2)
    y = np.arange(len(stations))
    for k, method in enumerate(("blind_mad", "utosf")):
        gain = np.stack(
            [
                v[0, :, METHODS.index("median")] - v[0, :, METHODS.index(method)]
                for v in stations.values()
            ]
        )
        for j, (label, data) in enumerate(
            [("Overall", gain.mean(axis=1))]
            + ([("L=16", gain[:, lengths.index(16)])] if 16 in lengths else [])
        ):
            bx.scatter(
                data,
                y + (2 * k + j - 1.5) * 0.13,
                marker=["o", "x"][j],
                color=f"C{k}",
                label=f"{method.replace('_', ' ')} ({label})",
            )
    bx.axvline(0, color="0.5", lw=1)
    bx.set(
        yticks=y,
        yticklabels=list(stations),
        xlabel="Median MAE minus method MAE (dB)",
        title="Paired gain by recording site",
    )
    bx.legend(fontsize=8)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=180)
