"""Recompute the registered metrics and diagnostic from the per-record table."""
import argparse
import csv
import json
from pathlib import Path

import numpy as np


def save_json(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + "\n",
                    encoding="utf-8")


def column(rows, key):
    return np.array([float(r[key]) for r in rows])


def fit_diagnostic(rows, cfg):
    train, val = ([r for r in rows if r["split"] == s and int(r["length"]) > 0]
                  for s in ("train", "validation"))
    y = column(train, "median_mae_db")
    options = []
    for index, threshold in enumerate(cfg["thresholds"]):
        key = f"fraction_{index}"
        x = column(train, key)
        intercept, slope = np.linalg.lstsq(np.column_stack((np.ones_like(x), x)), y,
                                           rcond=None)[0]
        predictions = intercept + slope * column(val, key)
        options.append({"threshold": threshold, "key": key, "intercept": float(intercept),
                        "slope": float(slope),
                        "validation_mae_db": float(np.mean(abs(column(val, "median_mae_db") - predictions)))})
    return {"duty_only": float(y.mean()), "candidates": options,
            "selected": min(options, key=lambda opt: (opt["validation_mae_db"], opt["threshold"]))}


def summarize(rows, model, cfg):
    test = [r for r in rows if r["split"] == "test"]
    by_length = {}
    for length in [0, *sorted(cfg["known_lengths"] + cfg["unseen_lengths"])]:
        group = sorted([r for r in test if int(r["length"]) == length], key=lambda r: int(r["seed"]))
        expected = list(range(cfg["test"]["start"], cfg["test"]["start"] + cfg["test"]["count"]))
        if [int(r["seed"]) for r in group] != expected:
            raise ValueError("Missing or repeated test record")
        by_length[length] = group
    metrics = ("median_mae_db", "mean_mae_db", "median_signed_db", "mean_signed_db")
    table = [{**{"length": length}, **{k: float(column(g, k).mean()) for k in metrics}}
             for length, g in by_length.items()]
    diff = column(by_length[1], "median_mae_db") - column(by_length[256], "median_mae_db")
    rng = np.random.default_rng(cfg["bootstrap_seed"])
    boot = rng.choice(diff, (cfg["bootstrap_draws"], len(diff)), replace=True).mean(axis=1)
    bounds = np.quantile(boot, [0.025, 0.975]).tolist()
    sel = model["selected"]
    unseen = [r for r in test if int(r["length"]) in cfg["unseen_lengths"]]
    actual = column(unseen, "median_mae_db")
    pred = sel["intercept"] + sel["slope"] * column(unseen, sel["key"])
    const_err = float(np.mean(abs(actual - model["duty_only"])))
    model_err = float(np.mean(abs(actual - pred)))
    clean = all(abs(table[0][key]) <= 0.30 for key in ("median_signed_db", "mean_signed_db"))
    return {"record_counts": {s: len({r["seed"] for r in rows if r["split"] == s})
                               for s in ("train", "validation", "test")},
            "rows": len(rows), "test_conditions": table,
            "paired_gap_db": float(diff.mean()), "paired_bootstrap_95_db": bounds,
            "clean_bias_check": clean, "continue_geometry": bool(clean and bounds[0] > 1),
            "unseen_baseline_mae_db": const_err, "unseen_diagnostic_mae_db": model_err,
            "unseen_gain_db": const_err - model_err, "continue_diagnostic": const_err-model_err >= 0.25}


def draw(summary, out):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    table = [r for r in summary["test_conditions"] if r["length"] > 0]
    fig, ax = plt.subplots(figsize=(7.1, 4.3), layout="constrained")
    for method, label, color in (("mean", "Mean Welch", "#b74d25"),
                                 ("median", "Median Welch", "#115b70")):
        ax.plot([r["length"] for r in table], [r[f"{method}_mae_db"] for r in table],
                marker="o", color=color, label=label)
    ax.set(xscale="log", xlabel="Burst length (samples)", ylabel="Mean absolute spectral error (dB)",
           title="Same sample duty and injected energy, different burst lengths")
    ax.set_xticks([r["length"] for r in table], labels=[str(r["length"]) for r in table])
    ax.grid(axis="y", alpha=0.25)
    ax.legend(frameon=False)
    fig.savefig(out, dpi=155)
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("run", type=Path)
    parser.add_argument("--plot", type=Path)
    parser.add_argument("--config", type=Path, default=Path("config/pilot.json"))
    args = parser.parse_args()
    cfg = json.loads(args.config.read_text(encoding="utf-8"))
    with (args.run / "records.csv").open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    fit = fit_diagnostic(rows, cfg)
    stored_fit = json.loads((args.run / "locked_model.json").read_text(encoding="utf-8"))
    summary = summarize(rows, fit, cfg)
    stored = json.loads((args.run / "summary.json").read_text(encoding="utf-8"))
    if summary != stored or fit != stored_fit:
        raise SystemExit("Recomputation differs from stored metrics or model")
    if args.plot:
        draw(summary, args.plot)
    print(json.dumps(summary, indent=2))

