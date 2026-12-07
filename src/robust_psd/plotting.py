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
