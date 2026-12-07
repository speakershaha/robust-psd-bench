"""M3 synthetic stress experiments. Each cell averages independent records."""

import platform
import time

import numpy as np
import scipy
import yaml
from scipy.signal import get_window

from .estimators import ESTIMATOR_REGISTRY
from .generators.bursts import matched_pwin_pair, poisson_burst_injection
from .generators.colored import (
    ar2_analytical_psd,
    generate_ar2_background,
    generate_pink_background,
    pink_analytical_psd,
)
from .generators.signals import matched_injection
from .metrics.spectral import band_error_db
from .runner import _save_json

N, FS, WIDTH, HOP = 8192, 1024, 256, 128
FREQ = np.fft.rfftfreq(WIDTH, 1 / FS)
TAPER = get_window("hann", WIDTH)
METHODS = ("mean", "median", "median_mean", "schwock_oracle", "blind_mad", "utosf")
BLIND = ("median", "blind_mad", "utosf")


def _rng(*key):
    return np.random.Generator(np.random.PCG64(key))


def _background(name, rng):
    if name == "ar2_colored":
        x, (_, a, b) = generate_ar2_background(N, FS, rng)
        variance = (1 + b) / ((1 - b) * ((1 + b) ** 2 - a**2))
        return x, ar2_analytical_psd(FREQ, FS), variance
    if name == "pink":
        grid = np.fft.rfftfreq(4 * N, 1 / FS)
        variance = pink_analytical_psd(grid, FS).sum() * FS / (4 * N)
        return (
            generate_pink_background(N, FS, rng),
            pink_analytical_psd(FREQ, FS),
            variance,
        )
    if name != "white":
        raise ValueError(f"Unknown background {name}")
    truth = np.full_like(FREQ, 2 / FS)
    truth[[0, -1]] /= 2
    return rng.normal(size=N), truth, 1.0


def _payload(count, rms, rng):
    x = rng.normal(size=count)
    return x * (rms / np.sqrt(np.mean(x**2)))


def _record(background, inj, methods, threshold):
    x, density, variance = background
    trace = x + inj
    frames = np.lib.stride_tricks.sliding_window_view(inj, WIDTH)[::HOP]
    energy = ((frames * TAPER) ** 2).sum(axis=1) / (TAPER @ TAPER)
    row = {
        "p_support": (energy > 0).mean(),
        "p_energy": (energy > (threshold or 0.0) * variance).mean(),
    }
    for name in methods:
        estimator = ESTIMATOR_REGISTRY[name]()
        if name == "schwock_oracle":
            for field in ("p_support", "p_energy"):
                result = estimator.estimate_oracle(
                    trace, FS, {"contaminated_fraction": row[field]}
                )
                mae, signed = band_error_db(FREQ, result.psd, density, (64, 448))
                label = name if field == "p_energy" else "oracle_support"
                row[label] = mae
                row[label + "_signed"] = signed
        else:
            result = estimator.estimate(trace, FS)
            row[name], row[name + "_signed"] = band_error_db(
                FREQ, result.psd, density, (64, 448)
            )
            if name == "blind_mad":
                row["p_hat"] = result.metadata["p_hat"]
    return row


def _average(rows):
    return {key: float(np.mean([r[key] for r in rows])) for key in rows[0]}


def _matrix(cfg):
    result = {}
    for color in cfg["backgrounds"]:
        for layout in cfg["arrivals"]:
            cells = {length: [] for length in cfg["lengths"]}
            for i in range(cfg["records"]):
                rng = _rng(cfg["seed"], 1, i)
                background = _background(color, rng)
                payload = _payload(256, 8, _rng(cfg["seed"], 1, i, 1))
                for length, rows in cells.items():
                    placement = _rng(cfg["seed"], 1, i, length, 2)
                    if length == 0:
                        inj = np.zeros(N)
                    elif layout == "stratified":
                        inj = matched_injection(
                            {"n": N, "active_samples": 256, "interference_rms": 8},
                            payload,
                            length,
                            placement,
                        )
                    elif layout == "poisson":
                        inj = poisson_burst_injection(
                            N, 256, length, payload, placement
                        )
                    else:
                        raise ValueError(f"Unknown layout {layout}")
                    rows.append(
                        _record(background, inj, METHODS, cfg["energy_threshold"])
                    )
            conditions = {str(k): _average(rows) for k, rows in cells.items()}
            # Preserve the seed pairing across all lengths during resampling.
            count = cfg["records"]
            draws = _rng(cfg["seed"], 5).integers(
                count, size=(cfg["bootstrap_draws"], count)
            )
            intervals = {}
            for name in METHODS:
                per_seed = np.mean(
                    [[r[name] for r in rows] for rows in cells.values()], axis=0
                )
                intervals[name] = np.quantile(
                    per_seed[draws].mean(axis=1), [0.025, 0.975]
                ).tolist()
            result[color + "_" + layout] = {
                "lengths": conditions,
                "overall": _average(list(conditions.values())),
                "overall_ci95": intervals,
            }
    return result


def _phase(cfg):
    cells = []
    for duty in cfg["duties"]:
        active = round(N * duty)
        for rms in cfg["inr_rms"]:
            rows = []
            for i in range(cfg["records"]):
                rng = _rng(cfg["seed"], 2, i)
                background = _background("white", rng)
                inj = poisson_burst_injection(
                    N, active, 16, _payload(active, rms, rng), rng
                )
                rows.append(_record(background, inj, BLIND, cfg["energy_threshold"]))
            cell = _average(rows)
            for name in BLIND[1:]:
                cell[name + "_minus_median"] = cell[name] - cell["median"]
            cells.append(dict(duty=duty, inr_rms=rms, **cell))
    return cells


def _paired(cfg):
    result = {}
    for target in cfg["target_windows"]:
        rows = []
        for i in range(cfg["paired_records"]):
            rng = _rng(cfg["seed"], 3, i, target)
            background = _background("white", rng)
            left, right, mask = matched_pwin_pair(
                N, WIDTH, HOP, target, _payload(256, 8, rng), rng
            )
            rows.append(
                [
                    _record(background, inj, BLIND, cfg["energy_threshold"])
                    for inj in (left, right)
                ]
            )
        draws = _rng(cfg["seed"], 4, target).integers(
            len(rows), size=(cfg["bootstrap_draws"], len(rows))
        )
        cell = {"p_support": float(mask.mean())}
        for name in BLIND:
            left, right = np.array([[a[name], b[name]] for a, b in rows]).T
            gaps = left - right
            cell[name] = {
                "concentrated": left.mean(),
                "dispersed": right.mean(),
                "gap": gaps.mean(),
                "ci95": np.quantile(gaps[draws].mean(axis=1), [0.025, 0.975]).tolist(),
            }
        result[str(target)] = cell
    return result


def run_stress(config, output, plot_dir=None):
    start = time.monotonic()
    cfg = yaml.safe_load(config.read_text(encoding="utf-8"))
    output.mkdir(parents=True, exist_ok=False)
    journal = {
        "config": cfg,
        "python": platform.python_version(),
        "numpy": np.__version__,
        "scipy": scipy.__version__,
        "rng": "PCG64",
        "status": "running",
    }
    _save_json(output / "run.json", journal)
    try:
        summary = {"matrix": _matrix(cfg), "phase": _phase(cfg), "paired": _paired(cfg)}
        if cfg["plots"] or plot_dir:
            from .stress_plots import plot_stress

            plot_stress(summary, cfg, plot_dir or output)
        _save_json(output / "summary.json", summary)
        journal["status"] = "done"
        return summary
    except Exception as exc:
        journal.update(status="failed", error=str(exc))
        raise
    finally:
        journal["wall_seconds"] = time.monotonic() - start
        _save_json(output / "run.json", journal)
