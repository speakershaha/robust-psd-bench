"""Paired white-noise benchmark with record-level bootstrap inference."""

import csv
import math
import platform
import time
from pathlib import Path

import numpy as np
import scipy
import yaml
from scipy.signal import get_window

from .estimators import ESTIMATOR_REGISTRY, OracleEstimator
from .generators.signals import (
    check_pilot_config,
    generate_white_paired_record,
    seed_range,
)
from .metrics.spectral import band_error_db
from .runner import _save_json


def _rows(cfg, split, estimators, taper):
    width, hop = cfg["window"], cfg["hop"]
    threshold = cfg.get("energy_threshold")
    if threshold is not None and (not math.isfinite(threshold) or threshold < 0):
        raise ValueError("Expected finite nonnegative energy threshold")
    for seed in seed_range(cfg[split]):
        for length, trace, inj in generate_white_paired_record(
            cfg, seed, cfg["lengths"]
        ):
            frames = np.lib.stride_tricks.sliding_window_view(inj, width)[::hop]
            energy = ((frames * taper)**2).sum(axis=1) / (taper @ taper)
            fraction = float((energy > (threshold or 0.0)).mean())
            row = {"split": split, "seed": seed, "length": length, "p_win": fraction}
            for name, estimator in estimators.items():
                kwargs = {"nperseg": width, "noverlap": width - hop}
                if isinstance(estimator, OracleEstimator):
                    estimate = estimator.estimate_oracle(
                        trace, cfg["fs"], {"contaminated_fraction": fraction}, **kwargs
                    )
                else:
                    estimate = estimator.estimate(trace, cfg["fs"], **kwargs)
                truth = np.full_like(estimate.freqs, 2 / cfg["fs"])
                truth[0] /= 2
                if width % 2 == 0:
                    truth[-1] /= 2
                row[name + "_mae_db"], row[name + "_signed_db"] = band_error_db(
                    estimate.freqs,
                    estimate.psd,
                    truth,
                    cfg["band_hz"],
                )
                if "saturated" in estimate.metadata:
                    row[name + "_saturated"] = int(estimate.metadata["saturated"])
                if "p_hat" in estimate.metadata:
                    row["p_hat"] = estimate.metadata["p_hat"]
            yield row


def _summarize(rows, cfg):
    # Shape every metric as condition x seed; identical resampled seeds for all contrasts.
    lengths = [0, *cfg["lengths"]]
    groups = [[r for r in rows if r["length"] == length] for length in lengths]
    metrics = {
        key: np.array([[r[key] for r in group] for group in groups])
        for key in rows[0]
        if key not in {"split", "seed", "length"}
    }
    if "p_hat" in metrics:
        metrics["p_hat_mae"] = abs(metrics["p_hat"] - metrics["p_win"])
    rng = np.random.default_rng(cfg["bootstrap_seed"])
    n = len(groups[0])
    samples = rng.integers(n, size=(cfg["bootstrap_draws"], n))

    def summarize_group(data):
        result = {k: float(v.mean()) for k, v in data.items()}
        for method in cfg["estimators"]:
            errors = data[method + "_mae_db"]
            result[method + "_ci95_db"] = np.quantile(
                errors[samples].mean(axis=1), [0.025, 0.975]
            ).tolist()
            if "median" in cfg["estimators"]:
                delta = errors - data["median_mae_db"]
                result[method + "_minus_median_ci95_db"] = np.quantile(
                    delta[samples].mean(axis=1),
                    [0.025, 0.975],
                ).tolist()
        return result

    conditions = [
        dict(length=length, **summarize_group({k: v[i] for k, v in metrics.items()}))
        for i, length in enumerate(lengths)
    ]
    return {
        "estimators": cfg["estimators"],
        "test_count": n,
        "test_conditions": conditions,
        "overall": summarize_group({k: v.mean(axis=0) for k, v in metrics.items()}),
        "clean_bias_check": {
            m: abs(conditions[0][m + "_signed_db"]) <= 0.30 for m in cfg["estimators"]
        },
    }


def run_benchmark(
    cfg_path: Path, out_dir: Path, time_budget_sec: float = 180.0
) -> dict:
    start = time.monotonic()
    if not math.isfinite(time_budget_sec) or time_budget_sec <= 0:
        raise ValueError("Expected a positive finite time budget")
    cfg = yaml.safe_load(cfg_path.read_text(encoding="utf-8"))
    check_pilot_config(dict(cfg, known_lengths=cfg["lengths"], unseen_lengths=[]))
    estimators = {name: ESTIMATOR_REGISTRY[name]() for name in cfg["estimators"]}
    if not estimators or not cfg["lengths"] or cfg["bootstrap_draws"] < 1:
        raise ValueError("Expected estimators, lengths and bootstrap draws")
    taper = get_window("hann", cfg["window"])
    out_dir.mkdir(parents=True, exist_ok=False)
    journal = {
        "config": cfg,
        "python": platform.python_version(),
        "scipy": scipy.__version__,
        "numpy": np.__version__,
        "status": "running",
        "time_budget_sec": time_budget_sec,
    }
    _save_json(out_dir / "run.json", journal)

    def check_time():
        if time.monotonic() - start > time_budget_sec:
            raise TimeoutError("Benchmark exceeded its time budget")

    try:
        test = []
        with (out_dir / "records.csv").open("w", encoding="utf-8", newline="") as file:
            writer = None
            for split in ("train", "validation", "test"):
                for row in _rows(cfg, split, estimators, taper):
                    check_time()
                    if writer is None:
                        writer = csv.DictWriter(
                            file, fieldnames=list(row), lineterminator="\n"
                        )
                        writer.writeheader()
                    writer.writerow(row)
                    if split == "test":
                        test.append(row)
        summary = _summarize(test, cfg)
        check_time()
        _save_json(out_dir / "summary.json", summary)
        journal["status"] = "done"
        return summary
    except BaseException as exc:
        journal.update(status="failed", error_type=type(exc).__name__)
        raise
    finally:
        journal["wall_seconds"] = time.monotonic() - start
        _save_json(out_dir / "run.json", journal)
