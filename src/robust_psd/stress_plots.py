"""Summary figures for the three M3 experiments."""

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from .stress import BLIND, METHODS


def plot_stress(data, cfg, output):
    output.mkdir(parents=True, exist_ok=True)

    def save(fig, name):
        fig.savefig(output / (name + ".png"), dpi=125)
        plt.close(fig)

    fig, axes = plt.subplots(
        len(cfg["backgrounds"]),
        len(cfg["arrivals"]),
        squeeze=False,
        figsize=(9, 8),
        layout="constrained",
        sharex=True,
    )
    for ax, (label, cell) in zip(axes.flat, data["matrix"].items(), strict=True):
        for name in METHODS:
            values = [r[name] for r in cell["lengths"].values()]
            ax.plot(range(len(values)), values, marker=".", label=name)
        ax.set(title=label.replace("_", " "), ylabel="Band MAE (dB)")
        ax.set_xticks(range(len(values)), list(cell["lengths"]))
        ax.set_xlabel("Burst length (samples)")
    fig.legend(
        *axes.flat[0].get_legend_handles_labels(), loc="outside lower center", ncol=3
    )
    save(fig, "stress_backgrounds")

    fig, axes = plt.subplots(1, 3, figsize=(11, 3.4), layout="constrained")
    for ax, metric in zip(
        axes, ["blind_mad_minus_median", "utosf_minus_median", "occupancy"]
    ):
        values = [
            r["p_hat"] - r["p_energy"] if metric == "occupancy" else r[metric]
            for r in data["phase"]
        ]
        limit = max(abs(np.array(values)).max(), 1e-8)
        im = ax.imshow(
            np.reshape(values, (len(cfg["duties"]), -1)),
            cmap="RdBu_r",
            vmin=-limit,
            vmax=limit,
        )
        ax.set_xticks(
            range(len(cfg["inr_rms"])),
            np.round(20 * np.log10(cfg["inr_rms"])).astype(int),
        )
        ax.set_yticks(
            range(len(cfg["duties"])), [f"{100 * d:.2f}" for d in cfg["duties"]]
        )
        ax.set(xlabel="INR (dB)", ylabel="Duty (%)")
        ax.set_title(
            {
                "occupancy": "Estimated − energy occupancy",
                "blind_mad_minus_median": "MAD − median (dB)",
                "utosf_minus_median": "UTOSF − median (dB)",
            }[metric]
        )
        fig.colorbar(im, ax=ax, shrink=0.7)
    save(fig, "failure_mode_heatmap")

    fig, ax = plt.subplots(figsize=(6, 3.3), layout="constrained")
    for i, cell in enumerate(data["paired"].values()):
        vals = np.array([cell[m]["gap"] for m in BLIND])
        bounds = np.array([cell[m]["ci95"] for m in BLIND]).T
        ax.errorbar(
            np.arange(3) + 0.12 * i,
            vals,
            yerr=[vals - bounds[0], bounds[1] - vals],
            fmt="o",
            capsize=4,
            label=f"{cell['p_support']:.1%} support",
        )
    ax.axhline(0, color="gray", lw=1)
    ax.set_xticks(range(3), BLIND)
    ax.set_ylabel("Concentrated − dispersed MAE (dB)")
    ax.legend()
    save(fig, "matched_pwin_control")
