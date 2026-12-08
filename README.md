English | [简体中文](README_CN.md)

# robust-psd-bench · v0.5.0

[![Benchmark checks](https://github.com/speakershaha/robust-psd-bench/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/speakershaha/robust-psd-bench/actions/workflows/ci.yml)
[![MIT License](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

[Interactive Showcase (GitHub Pages)](https://speakershaha.github.io/robust-psd-bench/)
## Five empirical studies

- **M1 · Round-1 pilot.** At fixed duty and injection energy, fragmenting a 256-sample burst into single samples increased median-Welch band MAE by 3.8823 dB.
- **M2 · Prior baselines.** At burst length 16, the blind correction reduces band MAE from 1.9110 to 0.9716 dB. Counting every touched frame drove the oracle to 4.3137 dB.
- **M3 · Stress matrix.** With identical 16/63 frame support masks, concentrating the injection reduced median-Welch MAE by 0.5923 dB relative to dispersing it. Window occupancy alone cannot describe placement.
- **M4 · Real hydrophones.** On six NOAA/Navy SanctSound CC0 sites with synthetic injections, UTOSF achieved the lowest overall MAE under both references (3.3572 dB paired, 3.9769 dB adjacent). Blind MAD improved on the synthetic length-16 baseline but lost to median Welch on the real-site average.
- **M5 · Confidence intervals.** At 75% overlap and AR(2) pole radius 0.95, nominal convolved peak coverage was 0.9050 and equivalent-count coverage was 0.9583. The finite Hann window attenuated the target peak by 0.277 dB.

[Empirical report](docs/REPORT.md) · [Mathematical reference](docs/THEORY.md) · [Literature and human review](docs/literature.md) · [Roadmap](ROADMAP.md) · [Citation](CITATION.cff) · [Optional workbench](workbench/README.md)

speakershaha reviewed and signed off on papers A–E against the primary texts on 2026-12-07.

![Band error and estimated versus true window occupancy across burst lengths](results/bench-v0.1/baselines_comparison.png)

## Real hydrophone validation (v0.4.0)

M4 applies the six locked estimators to six NOAA/Navy SanctSound sites. UTOSF had lower overall error than median Welch against both observed reference spectra. [Methods, results and limitations](docs/REPORT.md#m4--real-public-sensor-semi-synthetic-validation)

With the package installed in the active virtual environment, run:

```sh
python scripts/fetch_real_data.py --manifest configs/real_data_manifest.yaml --out data/raw
rpsd real configs/m4_real_semi_synth.yaml --data-dir data/raw --output outputs/real --plot outputs/real/real_sensor_comparison.png
```

## Reproduce the baseline and coverage studies

From the repository root in a Python 3.11+ virtual environment, choose a fresh output directory.

```
pip install -e ".[dev]"
pytest
rpsd coverage configs/m5_q2_coverage.yaml --output runs/q2 --plot runs/q2/coverage.png
rpsd bench configs/q1_baselines.yaml --output runs/q1 --plot runs/q1/comparison.png
```

## Paired benchmark

Each of 128 test seeds generates one background and one interference payload. The layout varies by burst length. Each contaminated record has 256 active samples out of 8192, with interference RMS 8. Sampling is at 1024 Hz. A periodic Hann taper spans 256 samples with a 128-sample hop. The first five numeric columns give mean absolute log-spectral error across 64–448 Hz, in dB. The final columns give estimated and true frame occupancy and their mean absolute difference. L=0 is clean. Σ weights all nine conditions equally. Values shown to four decimal places. [Full precision and 95% seed-paired bootstrap intervals](results/bench-v0.1/summary.json)

| L | Mean Welch | Median Welch | FINDCHIRP | Schwock (Oracle) | Blind MAD-Schwock | p̂ | p_win | MAE(p̂) |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0 | 0.4446 | 0.6247 | 0.6124 | 0.6247 | 0.6360 | 0.0097 | 0.0000 | 0.0097 |
| 1 | 4.7529 | 4.5443 | 4.5437 | 1.7356 | 4.4248 | 0.0186 | 1.0000 | 0.9814 |
| 4 | 4.7116 | 3.9999 | 4.0303 | 2.2764 | 3.9388 | 0.0093 | 1.0000 | 0.9907 |
| 8 | 4.6981 | 3.1409 | 3.2046 | 3.1345 | 2.9499 | 0.0283 | 0.8847 | 0.8564 |
| 16 | 4.6944 | 1.9110 | 1.9553 | 4.3137 | 0.9716 | 0.3162 | 0.5064 | 0.1902 |
| 32 | 4.6029 | 1.1320 | 1.1417 | 1.1983 | 0.7098 | 0.1966 | 0.2721 | 0.0758 |
| 64 | 4.5569 | 0.8001 | 0.7940 | 0.7565 | 0.6480 | 0.1171 | 0.1544 | 0.0393 |
| 128 | 4.4820 | 0.6963 | 0.6878 | 0.6567 | 0.6442 | 0.0804 | 0.0936 | 0.0167 |
| 256 | 4.4133 | 0.6620 | 0.6516 | 0.6346 | 0.6394 | 0.0593 | 0.0629 | 0.0118 |
| Σ | 4.1507 | 1.9457 | 1.9579 | 1.7034 | 1.7292 | 0.0928 | 0.4416 | 0.3524 |

## Estimators and information access

The blind interface accepts the observed trace, sampling rate and frame settings. Mean and median Welch aggregate all frames. FINDCHIRP alternates frames into two disjoint-within-group sets at 50% overlap, corrects each median for its group size and averages by group size. Blind MAD-Schwock flags frames whose log energy exceeds the median by 2.5 lower-tail scale units, with scale (median − Q25)/0.6745. Parameters were selected on train and validation seeds. [Selection data](ROADMAP.md)

Only the oracle interface receives the fraction of frames containing nonzero tapered injection. Both Schwock variants correct the observed median using an interpolated exponential order statistic at the effective clean quantile. They cap the fraction at 0.48 (oracle) or 0.45 (blind). The oracle hits its cap on every test record at lengths 1, 4 and 8 and on 82.03% at length 16. The blind cap never activates. On clean controls the detector flags 0.97% of frames and all methods meet the ±0.30 dB signed-bias gate.

At occupancy ≥50%, the background median can be unidentifiable. Nearly uniform contamination can raise the detector’s own baseline. Conversely, a small tapered injection can count toward occupancy while adding little spectral power. Exact exponential quantile expectations assume independent clean interior-bin powers and upper-tail separation. Overlapping frames, DC and Nyquist require separate treatment. The oracle supplies occupancy information and can overcorrect. The experiment covers synthetic stationary white noise. [Literature notes](docs/literature.md)

[Roadmap](ROADMAP.md) · [Round-1 protocol](docs/protocol.md) · [Immutable pilot archive](results/pilot-01/) · [Optional workbench](workbench/README.md)

## M3 stress benchmark (v0.3.0)

Compare UTOSF with five Welch baselines under colored noise and random burst arrivals. The phase diagram and matched-occupancy control quantify when blind estimators lose accuracy. [Empirical report](docs/REPORT.md)

```
rpsd stress configs/m3_stress.yaml --output runs/m3
rpsd audit configs/report_claims.yaml
```
