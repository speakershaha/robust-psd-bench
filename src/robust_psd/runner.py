"""Run the frozen Round-1 pilot and save its record-level outputs."""

import csv
import hashlib
import json
import math
import platform
import time
from pathlib import Path

import numpy as np
import scipy
from scipy.signal import get_window

from .estimators.welch import MeanWelchEstimator, MedianWelchEstimator
from .generators.signals import (
    check_pilot_config,
    generate_white_paired_record,
    seed_range,
)
from .metrics.spectral import band_error_db, fit_diagnostic, summarize_round01


def _save_json(path: Path, value: dict) -> None:
    path.write_text(
        json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + "\n",
        encoding="utf-8",
    )


def _record_rows(cfg, split, seed, lengths, taper, estimators, archive):
    width = cfg["window"]
    hop = cfg["hop"]
    window_norm = taper @ taper
    for length, trace, injection in generate_white_paired_record(cfg, seed, lengths):
        frames = np.lib.stride_tricks.sliding_window_view(injection, width)[::hop]
        window_energy = np.sum((frames * taper)**2, axis=1) / window_norm
        row = {
            "split": split, "seed": seed, "length": length,
            "injected_energy": float(injection @ injection), "windows": len(frames),
        }
        for index, threshold in enumerate(cfg["thresholds"]):
            row[f"fraction_{index}"] = float(np.mean(window_energy > threshold))
        for estimator in estimators:
            estimate = estimator.estimate(trace, cfg["fs"], nperseg=width, noverlap=width - hop)
            mae, signed = band_error_db(
                estimate.freqs, estimate.psd, 2 / cfg["fs"], cfg["band_hz"],
            )
            row[f"{estimate.method}_mae_db"] = mae
            row[f"{estimate.method}_signed_db"] = signed
            if archive is not None:
                archive[f"{estimate.method}_L{length}"] = estimate.psd
                archive["frequency_hz"] = estimate.freqs
        yield row


def run_round01_pilot(
    cfg_path: Path, out_dir: Path, time_budget_sec: float = 180.0,
) -> None:
    """Create a new output directory and lock the diagnostic before the test split."""
    if not math.isfinite(time_budget_sec) or time_budget_sec <= 0:
        raise ValueError("time_budget_sec must be finite and positive")
    config_bytes = cfg_path.read_bytes()
    cfg = json.loads(config_bytes.decode("utf-8"))
    check_pilot_config(cfg)
    out_dir.mkdir(parents=True, exist_ok=False)

    start = time.monotonic()
    cpu = time.process_time()

    def check_budget():
        if time.monotonic() - start > time_budget_sec:
            raise TimeoutError(f"Pilot exceeded {time_budget_sec:g} seconds")

    journal = {
        "benchmark": "round01_pilot", "status": "running",
        "config_sha256": hashlib.sha256(config_bytes).hexdigest(),
        "python": platform.python_version(), "numpy": np.__version__, "scipy": scipy.__version__,
        "gpu_used": False, "bootstrap_seed": cfg["bootstrap_seed"],
        "time_budget_sec": time_budget_sec,
    }
    _save_json(out_dir / "run.json", journal)
    try:
        taper = get_window("hann", cfg["window"], fftbins=True)
        estimators = MeanWelchEstimator(), MedianWelchEstimator()
        all_rows = []
        spectra = {}
        with (out_dir / "records.csv").open("w", newline="", encoding="utf-8") as file:
            writer = None
            for split in ("train", "validation", "test"):
                check_budget()
                lengths = list(cfg["known_lengths"])
                if split == "test":
                    diagnostic = fit_diagnostic(all_rows, cfg)
                    _save_json(out_dir / "locked_model.json", diagnostic)
                    lengths += cfg["unseen_lengths"]
                for seed in seed_range(cfg[split]):
                    check_budget()
                    exemplar = split == "test" and seed == cfg["test"]["start"]
                    rows = list(_record_rows(
                        cfg, split, seed, lengths, taper, estimators, spectra if exemplar else None,
                    ))
                    if writer is None:
                        writer = csv.DictWriter(file, fieldnames=list(rows[0]), lineterminator="\n")
                        writer.writeheader()
                    writer.writerows(rows)
                    all_rows.extend(rows)
                file.flush()
        check_budget()
        np.savez_compressed(out_dir / "example_spectra.npz", **spectra)
        summary = summarize_round01(all_rows, diagnostic, cfg)
        check_budget()
        _save_json(out_dir / "summary.json", summary)
        journal["status"] = "done"
    except BaseException as exc:
        journal["status"] = "failed"
        journal["error_type"] = type(exc).__name__
        raise
    finally:
        journal["wall_seconds"] = round(time.monotonic() - start, 4)
        journal["cpu_seconds"] = round(time.process_time() - cpu, 4)
        _save_json(out_dir / "run.json", journal)
