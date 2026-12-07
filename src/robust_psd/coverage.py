"""Pointwise median-Welch coverage on stationary Gaussian records."""

import json
import platform
from functools import lru_cache
from pathlib import Path

import numpy as np
import scipy
import yaml
from scipy.linalg import expm
from scipy.optimize import brentq
from scipy.signal import get_window, welch

from .estimators.welch import median_bias_factor
from .generators.colored import _coeffs, ar2_analytical_psd, generate_ar2_background


def ar2_autocovariance(
    a_coeffs: np.ndarray, innovation_std: float, max_lag: int
) -> np.ndarray:
    """Yule-Walker autocovariances for [a1,a2] or monic [1,a1,a2]."""
    a = np.asarray(a_coeffs, dtype=float)
    if a.shape == (2,):
        a = np.r_[1.0, a]
    if a.shape != (3,) or a[0] != 1 or max_lag < 0 or innovation_std < 0:
        raise ValueError("Expected monic AR(2), nonnegative scale and lag")
    if np.any(abs(np.roots(a)) >= 1):
        raise ValueError("Stationarity requires poles inside the unit circle")
    _, b, c = a
    cov = np.empty(max(2, max_lag + 1))
    cov[0] = innovation_std**2 * (1 + c) / ((1 - c) * ((1 + c) ** 2 - b * b))
    cov[1] = -b * cov[0] / (1 + c)
    for lag in range(2, len(cov)):
        cov[lag] = -b * cov[lag - 1] - c * cov[lag - 2]
    return cov[: max_lag + 1]


def window_convolved_psd(autocov: np.ndarray, fs: float, window_weights: np.ndarray):
    """Expected one-sided density on the taper's natural Fourier grid."""
    w = np.asarray(window_weights, dtype=float)
    length = len(w)
    if length == 0 or len(autocov) < length or fs <= 0 or not np.any(w):
        raise ValueError("Expected a nonzero taper, positive fs and L autocovariances")
    rw = np.correlate(w, w, mode="full")[length - 1 :]
    folded = np.asarray(autocov[:length]) * rw
    folded[1:] += folded[:0:-1].copy()
    power = 2 * np.fft.rfft(folded).real / (fs * rw[0])
    power[0] /= 2
    if length % 2 == 0:
        power[-1] /= 2
    return np.fft.rfftfreq(length, 1 / fs), power


def equivalent_dof(k, w, hop):
    """Equivalent independent segment count (half the mean-Welch EDOF)."""
    if k < 1 or hop < 1:
        raise ValueError("Expected positive segment count and hop")
    energy = w @ w
    penalty = 0.0
    for m in range(1, min(k, (len(w) - 1) // hop + 1)):
        offset = m * hop
        penalty += (1 - m / k) * (w[:-offset] @ w[offset:] / energy) ** 2
    return k / (1 + 2 * penalty)


@lru_cache
def _pivot(k):
    # Ascending exponential spacings are independent. An even median adds
    # half the next spacing, doubling its rate. Absorption time gives the CDF.
    rates = np.arange(k, k - (k + 1) // 2, -1)
    if k % 2 == 0:
        rates = np.r_[rates, k]
    generator = np.diag(-rates) + np.diag(rates[:-1], 1)

    def quantile(p):
        return brentq(lambda x: 1 - expm(x * generator)[0].sum() - p, 0, 12)

    return np.array([quantile(0.025), quantile(0.975)]) / median_bias_factor(k)


def _limits(count):
    lo, hi = int(np.floor(count)), int(np.ceil(count))
    return _pivot(lo) + (count - lo) * (_pivot(hi) - _pivot(lo))


def _scores(test, limits, targets, bands):
    lower, upper = test / limits[1], test / limits[0]
    width = 10 * np.log10(upper / lower)
    scores = {}
    for region, bins in bands.items():
        scores[region] = {"median_width_db": float(np.median(width[:, bins]))}
        for name, target in targets.items():
            covered = (lower <= target) & (target <= upper)
            per_bin = covered[:, bins].mean(axis=0)
            scores[region][name] = float(per_bin.mean())
            scores[region][name + "_per_bin"] = per_bin.tolist()
    return scores


def run_coverage(config: Path, output: Path, plot: Path | None = None):
    cfg = yaml.safe_load(config.read_text(encoding="utf-8"))
    n, length, fs = (cfg[key] for key in ("n", "nperseg", "fs"))
    w = get_window("hann", length)
    seeds = cfg["seeds"]
    if seeds["calibration"] == seeds["test"]:
        raise ValueError("Calibration and test require disjoint seeds")
    if output.exists() and any(output.iterdir()):
        raise ValueError("Choose a fresh output directory")
    if plot and plot.exists():
        raise ValueError("Choose a fresh plot path")
    summary = {}
    for idx, (process, radius) in enumerate(cfg["processes"].items()):
        records = {}
        for split, seed in seeds.items():
            rng = np.random.Generator(
                np.random.PCG64(np.random.SeedSequence([seed, idx]))
            )
            records[split] = np.array(
                [
                    generate_ar2_background(n, fs, rng, radius, 0.2)[0]
                    for _ in range(cfg["records"][split])
                ]
            )
        ac = ar2_autocovariance(_coeffs(radius, 0.2), 1.0, length - 1)
        f, conv = window_convolved_psd(ac, fs, w)
        true = ar2_analytical_psd(f, fs, radius, 0.2)
        peak = int(np.argmin(abs(f / fs - 0.2)))
        bands = {
            "peak": [peak],
            "flat": np.flatnonzero((f / fs >= 0.35) & (f / fs <= 0.45)),
        }
        cells = {}
        for overlap in cfg["overlaps"]:
            hop = round(length * (1 - overlap))
            k = 1 + (n - length) // hop
            effective = equivalent_dof(k, w, hop)
            estimates = {
                split: welch(
                    x,
                    fs,
                    window=w,
                    nperseg=length,
                    noverlap=length - hop,
                    detrend=False,
                    average="median",
                )[1]
                for split, x in records.items()
            }
            limits = {
                "nominal": _limits(k),
                "equivalent_dof": _limits(effective),
                "empirical_calibrated": np.quantile(
                    estimates["calibration"] / conv, [0.025, 0.975], axis=0
                ),
            }
            cells[str(round(100 * overlap))] = {
                "k": k,
                "k_eff": effective,
                **{
                    method: _scores(
                        estimates["test"], bounds, {"true": true, "conv": conv}, bands
                    )
                    for method, bounds in limits.items()
                },
            }
        summary[process] = {
            "peak_hz": f[peak],
            "flat_hz": f[bands["flat"]].tolist(),
            "peak_smoothing_db": 10 * np.log10(conv[peak] / true[peak]),
            "overlaps": cells,
        }
    output.mkdir(parents=True, exist_ok=True)
    for name, data in [
        ("summary", summary),
        (
            "run",
            {
                "config": cfg,
                "numpy": np.__version__,
                "scipy": scipy.__version__,
                "python": platform.python_version(),
                "rng": "PCG64 SeedSequence([split seed, process index]); burn-in 2048",
            },
        ),
    ]:
        (output / f"{name}.json").write_text(
            json.dumps(data, indent=2) + "\n", encoding="utf-8"
        )
    if plot:
        _plot(summary, plot)
    return summary


def _plot(summary, path):
    from matplotlib.figure import Figure

    fig = Figure(figsize=(10, 4), layout="constrained")
    axes = fig.subplots(1, 2, sharey=True)
    colors = ["#1b7166", "#a94c24", "#495cb4"]
    for ax in axes:
        ax.axhspan(92, 98, color=".94")
        ax.axhline(95, color=".4", ls="--", lw=1)
        ax.set(xlabel="Window overlap (%)", xticks=[0, 50, 75])
    for (process, row), color in zip(summary.items(), colors):
        cells = row["overlaps"]
        for target, ls, marker in [("true", "-", "o"), ("conv", "--", "x")]:
            axes[0].plot(
                [int(x) for x in cells],
                [100 * c["nominal"]["peak"][target] for c in cells.values()],
                ls=ls,
                marker=marker,
                color=color,
                label=process if target == "true" else None,
            )
    for method, color in zip(
        ("nominal", "equivalent_dof", "empirical_calibrated"), colors
    ):
        cells = summary["ar2_r095"]["overlaps"]
        axes[1].plot(
            [int(x) for x in cells],
            [100 * c[method]["peak"]["conv"] for c in cells.values()],
            marker="o",
            label=method.replace("_", " "),
            color=color,
        )
    axes[0].set(
        title="Nominal interval at the peak bin", ylabel="Test records covered (%)"
    )
    axes[0].legend(title="Solid ○  true   /   dashed ×  convolved", fontsize=8)
    axes[1].set_title("AR(2), r = 0.95 · convolved peak")
    axes[1].legend(fontsize=8)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=180)
