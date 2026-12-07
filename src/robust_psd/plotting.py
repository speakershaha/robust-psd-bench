"""Render the Round-1 burst geometry comparison."""

from pathlib import Path


def plot_round01_geometry(summary: dict, out_path: Path) -> None:
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from matplotlib.figure import Figure

    table = [row for row in summary["test_conditions"] if row["length"] > 0]
    lengths = [row["length"] for row in table]
    fig = Figure(figsize=(7.1, 4.3), layout="constrained")
    FigureCanvasAgg(fig)
    ax = fig.subplots()
    for method, label, color in (
        ("mean", "Mean Welch", "#b74d25"), ("median", "Median Welch", "#115b70"),
    ):
        ax.plot(
            lengths, [row[f"{method}_mae_db"] for row in table],
            marker="o", color=color, label=label,
        )
    ax.set(
        xscale="log", xlabel="Burst length (samples)", ylabel="Mean absolute spectral error (dB)",
        title="Same sample duty and injected energy, different burst lengths",
    )
    ax.set_xticks(lengths, labels=[str(length) for length in lengths])
    ax.grid(axis="y", alpha=0.25)
    ax.legend(frameon=False)
    fig.savefig(out_path, dpi=155)


def plot_baseline_comparison(summary: dict, out_path: Path) -> None:
    """Compare band error and window occupancy at positive burst lengths."""
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from matplotlib.figure import Figure
    from matplotlib.ticker import PercentFormatter

    labels = {"mean": "Mean Welch", "median": "Median Welch",
              "median_mean": "FINDCHIRP Median-Mean", "schwock_oracle": "Schwock (Oracle)",
              "blind_mad": "Blind MAD-Schwock"}
    rows = sorted((r for r in summary["test_conditions"] if r["length"]), key=lambda r: r["length"])
    x = [r["length"] for r in rows]
    fig = Figure(figsize=(10.5, 4.5), layout="constrained")
    FigureCanvasAgg(fig)
    left, right = fig.subplots(1, 2)
    for method, marker in zip(summary["estimators"], ("o", "s", "^", "D", "v")):
        left.plot(x, [r[method+"_mae_db"] for r in rows], marker=marker,
                  markersize=4, label=labels[method])
    high = [r["length"] for r in rows if r["p_win"] >= .5]
    if high:
        left.axvspan(min(high)/1.08, max(high)*1.08, color="0.90", zorder=0)
        left.text(.02, .98, "Grey: true occupancy ≥ 50%", transform=left.transAxes,
                  va="top", fontsize=8)
    left.set(title="Spectral error", ylabel="Band MAE (dB)")
    right.plot(x, [r["p_win"] for r in rows], "o-", label="True window fraction")
    if "p_hat" in rows[0]:
        right.plot(x, [r["p_hat"] for r in rows], "s-", label="Blind estimate")
    right.axhline(.5, color="0.45", linestyle="--", label="Median breakdown")
    right.yaxis.set_major_formatter(PercentFormatter(1))
    right.set(title="Window contamination", ylabel="Fraction of frames")
    for ax in (left, right):
        ax.set(xscale="log", xlabel="Burst length (samples)")
        ax.set_xticks(x, labels=[str(v) for v in x])
        ax.grid(axis="y", alpha=.22)
        ax.legend(frameon=False, fontsize=8)
    fig.savefig(out_path, dpi=160)
