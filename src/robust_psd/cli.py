"""Command-line entry points for the Round-1 benchmark."""

import argparse
import csv
import json
import math
from pathlib import Path

DEFAULT_CONFIG = Path("configs/round01_pilot.json")


def _read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _same_result(actual, stored) -> bool:
    if type(actual) is not type(stored):
        return False
    if isinstance(actual, dict):
        return actual.keys() == stored.keys() and all(
            _same_result(value, stored[key]) for key, value in actual.items()
        )
    if isinstance(actual, list):
        return len(actual) == len(stored) and all(
            _same_result(left, right) for left, right in zip(actual, stored)
        )
    if isinstance(actual, float):
        return math.isclose(actual, stored, rel_tol=0, abs_tol=1e-12)
    return actual == stored


def _analyze(run_dir: Path, cfg_path: Path) -> dict:
    from .metrics.spectral import fit_diagnostic, summarize_round01

    cfg = _read_json(cfg_path)
    with (run_dir / "records.csv").open(encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))
    model = fit_diagnostic(rows, cfg)
    summary = summarize_round01(rows, model, cfg)
    if not _same_result(model, _read_json(run_dir / "locked_model.json")):
        raise ValueError("Recomputation differs from stored locked model")
    if not _same_result(summary, _read_json(run_dir / "summary.json")):
        raise ValueError("Recomputation differs from stored summary")
    return summary


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)

    run = commands.add_parser("run", help="replay the pilot into a new directory")
    run.add_argument("config", type=Path)
    run.add_argument("--output", type=Path, required=True)

    analyze = commands.add_parser("analyze", help="recompute metrics and the locked model")
    analyze.add_argument("run_dir", type=Path)
    analyze.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    analyze.add_argument("--plot", type=Path)

    verify = commands.add_parser("verify", help="reconstruct the exemplar spectra independently")
    verify.add_argument("run_dir", type=Path)
    verify.add_argument("--config", type=Path, default=DEFAULT_CONFIG)

    plot = commands.add_parser("plot", help="plot the stored summary")
    plot.add_argument("run_dir", type=Path)
    plot.add_argument("--output", type=Path, required=True)

    bench = commands.add_parser("bench", help="compare paired PSD estimates")
    bench.add_argument("config", type=Path)
    bench.add_argument("--output", type=Path, required=True)
    bench.add_argument("--plot", type=Path)

    coverage = commands.add_parser("coverage", help="evaluate median-Welch interval coverage")
    coverage.add_argument("config", type=Path)
    coverage.add_argument("--output", type=Path, required=True)
    coverage.add_argument("--plot", type=Path)

    real = commands.add_parser("real", help="validate on verified sensor recordings")
    real.add_argument("config", type=Path)
    real.add_argument("--data-dir", type=Path, required=True)
    real.add_argument("--output", type=Path, required=True)
    real.add_argument("--plot", type=Path)
    stress = commands.add_parser("stress", help="run three paired stress experiments")
    stress.add_argument("config", type=Path)
    stress.add_argument("--output", type=Path, required=True)
    stress.add_argument("--plot-dir", type=Path)
    audit = commands.add_parser("audit", help="check document claims against artifacts")
    audit.add_argument("manifest", type=Path)
    args = parser.parse_args(argv)
    try:
        if args.command == "audit":
            from .audit import verify_claims

            report = verify_claims(args.manifest, args.manifest.resolve().parent.parent)
            print(json.dumps(report, indent=2))
            return int(not report["passed"])
        elif args.command == "coverage":
            from .coverage import run_coverage

            run_coverage(args.config, args.output, args.plot)
        elif args.command == "real":
            from .real_data import run_real

            run_real(args.config, args.data_dir, args.output, args.plot)
        elif args.command == "stress":
            from .stress import run_stress

            run_stress(args.config, args.output, args.plot_dir)
        elif args.command == "bench":
            from .benchmark import run_benchmark

            summary = run_benchmark(args.config, args.output)
            if args.plot:
                from .plotting import plot_baseline_comparison

                plot_baseline_comparison(summary, args.plot)
        elif args.command == "run":
            from .runner import run_round01_pilot

            run_round01_pilot(args.config, args.output)
        elif args.command == "analyze":
            summary = _analyze(args.run_dir, args.config)
            if args.plot:
                from .plotting import plot_round01_geometry

                plot_round01_geometry(summary, args.plot)
            print(json.dumps(summary, indent=2))
        elif args.command == "verify":
            from .verify import verify_exemplar_spectra

            print(json.dumps(verify_exemplar_spectra(args.run_dir, args.config), indent=2))
        else:
            from .plotting import plot_round01_geometry

            plot_round01_geometry(_read_json(args.run_dir / "summary.json"), args.output)
    except (OSError, ValueError, KeyError, AssertionError) as exc:
        parser.exit(1, f"rpsd {args.command}: {exc}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
