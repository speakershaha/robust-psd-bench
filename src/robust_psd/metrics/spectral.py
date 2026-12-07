"""Spectral errors and the registered Round-1 diagnostic."""

import numpy as np

from ..generators.signals import seed_range


def band_error_db(
    freqs: np.ndarray, psd: np.ndarray, true_psd: float | np.ndarray,
    band_hz: tuple[float, float],
) -> tuple[float, float]:
    band = (freqs >= band_hz[0]) & (freqs <= band_hz[1])
    truth = np.broadcast_to(true_psd, psd.shape)
    if not np.any(band):
        raise ValueError("Evaluation band contains no frequency bins")
    db_error = 10 * np.log10(psd[band] / truth[band])
    if not np.isfinite(db_error).all():
        raise ValueError("Evaluation band contains nonfinite spectral errors")
    return float(np.mean(np.abs(db_error))), float(np.mean(db_error))


def _column(rows, key):
    return np.array([float(row[key]) for row in rows])


def fit_diagnostic(rows: list[dict], cfg: dict) -> dict:
    train, validation = (
        [row for row in rows if row["split"] == split and int(row["length"]) > 0]
        for split in ("train", "validation")
    )
    y = _column(train, "median_mae_db")
    validation_y = _column(validation, "median_mae_db")
    options = []
    for index, threshold in enumerate(cfg["thresholds"]):
        key = f"fraction_{index}"
        x = _column(train, key)
        intercept, slope = np.linalg.lstsq(
            np.column_stack((np.ones_like(x), x)), y, rcond=None,
        )[0]
        predictions = intercept + slope * _column(validation, key)
        options.append({
            "threshold": threshold, "key": key,
            "intercept": float(intercept), "slope": float(slope),
            "validation_mae_db": float(np.mean(abs(validation_y - predictions))),
        })
    return {
        "duty_only": float(y.mean()), "candidates": options,
        "selected": min(options, key=lambda opt: (opt["validation_mae_db"], opt["threshold"])),
    }


def summarize_round01(rows: list[dict], model: dict, cfg: dict) -> dict:
    test = [row for row in rows if row["split"] == "test"]
    by_length = {}
    expected = list(seed_range(cfg["test"]))
    lengths = sorted(cfg["known_lengths"] + cfg["unseen_lengths"])
    for length in [0, *lengths]:
        group = sorted(
            (row for row in test if int(row["length"]) == length),
            key=lambda row: int(row["seed"]),
        )
        if [int(row["seed"]) for row in group] != expected:
            raise ValueError("Missing or repeated test record")
        by_length[length] = group
    metrics = ("median_mae_db", "mean_mae_db", "median_signed_db", "mean_signed_db")
    table = [
        {"length": length, **{key: float(_column(group, key).mean()) for key in metrics}}
        for length, group in by_length.items()
    ]

    diff = _column(by_length[1], "median_mae_db") - _column(by_length[256], "median_mae_db")
    rng = np.random.default_rng(cfg["bootstrap_seed"])
    boot = rng.choice(diff, (cfg["bootstrap_draws"], len(diff)), replace=True).mean(axis=1)
    bounds = np.quantile(boot, [0.025, 0.975]).tolist()

    selected = model["selected"]
    unseen = [row for row in test if int(row["length"]) in cfg["unseen_lengths"]]
    actual = _column(unseen, "median_mae_db")
    pred = selected["intercept"] + selected["slope"] * _column(unseen, selected["key"])
    const_err = float(np.mean(abs(actual - model["duty_only"])))
    model_err = float(np.mean(abs(actual - pred)))
    clean = all(abs(table[0][key]) <= 0.30 for key in ("median_signed_db", "mean_signed_db"))
    return {
        "record_counts": {
            split: len({row["seed"] for row in rows if row["split"] == split})
            for split in ("train", "validation", "test")
        },
        "rows": len(rows), "test_conditions": table,
        "paired_gap_db": float(diff.mean()), "paired_bootstrap_95_db": bounds,
        "clean_bias_check": clean, "continue_geometry": bool(clean and bounds[0] > 1),
        "unseen_baseline_mae_db": const_err, "unseen_diagnostic_mae_db": model_err,
        "unseen_gain_db": const_err - model_err, "continue_diagnostic": const_err - model_err >= 0.25,
    }
