"""Generate independent records, fit the diagnostic, then unseal the test split."""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import platform
import subprocess
import time

os.environ["OPENBLAS_NUM_THREADS"] = "1"
os.environ["OMP_NUM_THREADS"] = "1"

import numpy as np
import scipy
from scipy.signal import get_window, welch
from researchclaw.pipeline.stages import Stage, StageStatus, advance

from analyze import fit_diagnostic, summarize, save_json


def check_inputs(cfg):
    lengths = cfg["known_lengths"] + cfg["unseen_lengths"]
    assert len(set(lengths)) == len(lengths)
    assert all(cfg["active_samples"] % length == 0 for length in lengths)
    assert cfg["n"] % cfg["active_samples"] == 0
    ids = [s for split in ("train", "validation", "test") for s in seeds(cfg[split])]
    assert len(ids) == len(set(ids)), "Split seed collision"


def seeds(split):
    return range(split["start"], split["start"] + split["count"])


def matched_injection(cfg, payload, length, rng):
    active = cfg["active_samples"]
    n = cfg["n"]
    count = active // length
    width = n // count
    starts = np.arange(count) * width + rng.integers(width - length + 1, size=count)
    positions = (starts[:, None] + np.arange(length)).ravel()
    injection = np.zeros(n)
    injection[positions] = payload
    assert len(np.unique(positions)) == active
    assert np.isclose(injection @ injection, active * cfg["interference_rms"]**2)
    return injection


def record(cfg, split, seed, lengths, archive):
    rng = np.random.Generator(np.random.PCG64(seed))
    noise = rng.normal(size=cfg["n"])
    payload = rng.normal(size=cfg["active_samples"])
    payload *= cfg["interference_rms"] / np.sqrt(np.mean(payload**2))
    hann = get_window("hann", cfg["window"], fftbins=True)
    window_norm = hann @ hann
    rows = []
    for length in [0, *lengths]:
        injection = np.zeros_like(noise)
        if length:
            layout_rng = np.random.default_rng([seed, length, 987])
            injection = matched_injection(cfg, payload, length, layout_rng)
        trace = noise + injection
        frames = np.lib.stride_tricks.sliding_window_view(injection, cfg["window"])[::cfg["hop"]]
        window_energy = np.sum((frames * hann)**2, axis=1) / window_norm
        row = {"split": split, "seed": seed, "length": length,
               "injected_energy": float(injection @ injection), "windows": len(frames)}
        for index, threshold in enumerate(cfg["thresholds"]):
            row[f"fraction_{index}"] = float(np.mean(window_energy > threshold))
        for method in ("mean", "median"):
            freq, density = welch(trace, fs=cfg["fs"], window=hann, nperseg=cfg["window"],
                                  noverlap=cfg["window"] - cfg["hop"], detrend=False,
                                  scaling="density", average=method)
            band = (freq >= cfg["band_hz"][0]) & (freq <= cfg["band_hz"][1])
            db_error = 10 * np.log10(density[band] / (2 / cfg["fs"]))
            assert np.isfinite(db_error).all()
            row[f"{method}_mae_db"] = float(np.mean(np.abs(db_error)))
            row[f"{method}_signed_db"] = float(np.mean(db_error))
            if archive is not None:
                archive[f"{method}_L{length}"] = density
                archive["frequency_hz"] = freq
            if method == "mean" and seed == cfg["train"]["start"] and length == 0:
                parts = np.lib.stride_tricks.sliding_window_view(trace, len(hann))[::cfg["hop"]]
                manual = np.mean(abs(np.fft.rfft(parts * hann))**2, axis=0)
                manual *= 1 / (cfg["fs"] * window_norm)
                manual[1:-1] *= 2
                np.testing.assert_allclose(manual, density, rtol=1e-12)
        rows.append(row)
    return rows


def run(cfg_path, out):
    cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    check_inputs(cfg)
    out.mkdir(parents=True, exist_ok=False)
    start = time.monotonic()
    cpu = time.process_time()
    stage = Stage.EXPERIMENT_RUN
    state = advance(stage, StageStatus.PENDING, "start").status
    journal = {"stage": stage.name, "states": [state.value],
               "commit": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
               "config_sha256": hashlib.sha256(cfg_path.read_bytes()).hexdigest(),
               "python": platform.python_version(), "numpy": np.__version__, "scipy": scipy.__version__,
               "gpu_used": False, "bootstrap_seed": cfg["bootstrap_seed"]}
    save_json(out / "run.json", journal)
    try:
        all_rows = []
        spectra = {}
        with (out / "records.csv").open("w", newline="", encoding="utf-8") as f:
            writer = None
            for split in ("train", "validation", "test"):
                lengths = list(cfg["known_lengths"])
                if split == "test":
                    diagnostic = fit_diagnostic(all_rows, cfg)
                    save_json(out / "locked_model.json", diagnostic)
                    lengths += cfg["unseen_lengths"]
                for seed in seeds(cfg[split]):
                    if time.monotonic() - start > 180:
                        raise TimeoutError("Pilot exceeded 180 seconds")
                    sample = spectra if split == "test" and seed == cfg["test"]["start"] else None
                    rows = record(cfg, split, seed, lengths, sample)
                    if writer is None:
                        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
                        writer.writeheader()
                    writer.writerows(rows)
                    all_rows.extend(rows)
                f.flush()
        np.savez_compressed(out / "example_spectra.npz", **spectra)
        save_json(out / "summary.json", summarize(all_rows, diagnostic, cfg))
        terminal = "succeed"
    except BaseException as exc:
        journal["error_type"] = type(exc).__name__
        terminal = "fail"
        raise
    finally:
        journal["states"].append(advance(stage, state, terminal).status.value)
        journal["wall_seconds"] = round(time.monotonic() - start, 4)
        journal["cpu_seconds"] = round(time.process_time() - cpu, 4)
        save_json(out / "run.json", journal)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path, help="new directory; existing output is preserved")
    parser.add_argument("--config", type=Path, default=Path("config/pilot.json"))
    args = parser.parse_args()
    run(args.config, args.output)

