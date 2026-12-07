# Burst geometry and background spectral error

At fixed interference energy, changing where a burst lands within overlapping Hann windows changes the error of the estimated background spectrum. In the matched-mask experiment, the dispersed layout produced higher mean absolute error for all three blind estimators at both occupancies. The effect size depended on the estimator.

## From sample duty to window occupancy

Round-1 held the background and interference payload fixed within each independent white-noise record. The paired median-Welch gap between one-sample and 256-sample bursts was **3.8823 dB** (95% record-bootstrap interval 3.8589–3.9057). On unseen burst lengths the occupancy diagnostic reduced absolute prediction error by **1.1117 dB** relative to the duty-only predictor. [Pilot results](../results/pilot-01/summary.json)

M2 exposed a limitation of support occupancy. At length 16, the support oracle had **4.3137 dB** MAE, versus **1.9110 dB** for median Welch. M3 repeated the comparison on fresh white/stratified records. The fraction of frames with any tapered injection was **0.5159**. Requiring taper-normalized injection energy above one quarter of background variance reduced the fraction to **0.3671**. On the same records the support oracle had **4.3457 dB** MAE and the energy oracle had **1.5741 dB**. The corresponding signed errors were −4.3457 and −1.5453 dB. Counting weak edge overlaps exaggerated the downward median correction. [M2 benchmark](../results/bench-v0.1/summary.json)

## Background and arrival matrix

Each cell averages 48 independent records at each of six equally weighted lengths (clean, 1, 4, 16, 64, 256). Each injected record has 256 active samples, RMS 8 on active samples, and 8192 total samples. Burst layouts and lengths share payload and background within a seed. Random arrivals condition on the burst count and use uniform non-overlapping placements. The background models retain their specified physical scales, so changing color also changes broadband INR. Error is mean absolute log-density error over 64–448 Hz using 256-sample periodic Hann windows at 50% overlap and 1024 Hz sampling.

![Band MAE by burst length, background and arrival process](../results/stress-v0.3/stress_backgrounds.png)

The adaptive estimator blends Type-II censored exponential means. For rank m, this mean averages the first m normalized order spacings. Independent exponential powers give each spacing the same mean and variance, so averaging m spacings gives variance θ²/m. At each candidate split, the algorithm pools the gamma-bias-corrected log ratio of upper to lower spacing means over interior bins. A one-sided two-rate profile likelihood, capped at 16 effective frequency replicates, competes against the common-rate model with a log(K × replicates) plus log(bank size) penalty. Softmax weights blend the candidate estimates. This broadband rule is a project baseline inspired by adaptive order-statistic filtering. Exact fixed-rank moments apply to independent exponential draws. Overlap and data-dependent rank selection affect the Welch estimator. [Literature notes](literature.md)

For clean white records UTOSF had **0.4492 dB** MAE and **−0.0366 dB** signed error. Median Welch had **0.6502 dB** MAE. At L=4 under stratified arrivals UTOSF reached 4.1699 dB versus 4.0206 dB for median Welch. A small selectable rank alone does not ensure accurate background recovery when the lower order statistics also contain interference.

## Duty and interference strength

![Differences from median Welch and errors in estimated occupancy](../results/stress-v0.3/failure_mode_heatmap.png)

At L=16 on white noise, increasing duty from 3.125% to 12.5% at 30 dB INR drove the MAD detector's mean flagged fraction from 0.351 to below 0.001. At 12.5% duty the energy oracle counted 0.877. Here UTOSF reduced MAE by 5.321 dB relative to median Welch, yet retained about 13.27 dB error. At 3.125% duty and 20 dB INR, blind MAD improved on the median by 1.095 dB while UTOSF increased error by 0.751 dB. These are cell means over 48 independent records. [Full grid](../results/stress-v0.3/summary.json)

## Matched-mask control

The two traces in each pair share background, active sample count, total injection energy, and the exact boolean support mask. With 50% overlap, a sample near one frame's center also lies near its neighbor's edge. We placed bursts there in the concentrated layout and split the same waveform into equal-energy pieces around the crossover between neighboring frames in the dispersed layout. Mask locations vary across seeds. The experiment controls support occupancy while allowing tapered energy and spectral content to change together.

![Paired differences and 95% record-bootstrap intervals](../results/stress-v0.3/matched_pwin_control.png)

| Contaminated frames | Estimator | Concentrated minus dispersed MAE, dB | 95% paired interval |
|---|---|---:|---:|
|16/63|Median|−0.5923|[−0.6077, −0.5771]|
|16/63|Blind MAD|−0.1036|[−0.1218, −0.0840]|
|16/63|UTOSF|−1.0436|[−1.0789, −1.0020]|
|25/63|Median|−0.9606|[−0.9829, −0.9385]|
|25/63|Blind MAD|−0.9606|[−0.9910, −0.9284]|
|25/63|UTOSF|−0.5081|[−0.5318, −0.4841]|

Intervals use 4000 resamples of 64 independent paired records per mask size. They describe these placements and contiguous masks. M4 should split real backgrounds by device or session, establish a background reference from held-out clean intervals, and measure the effect of drift on the blind energy detector before interpreting its occupancy estimates. [Configuration and seeds](../configs/m3_stress.yaml)

## M4 · Real Public Sensor Semi-Synthetic Validation

Six five-second mono WAV soundscape excerpts from the NOAA Office of National Marine Sanctuaries and U.S. Navy SanctSound project supply the observed background. CI01 and CI02 sampled at 96 kHz. FK01, FK02, GR01 and GR02 sampled at 48 kHz. We selected the first archive-listed soundscape WAV below one million bytes at each of these sites before scoring. NOAA NCEI archives the products under CC0-1.0. The manifest pins object generations, byte counts and SHA-256 digests. [NOAA data products and license](https://www.fisheries.noaa.gov/inport/item/80343) | [Recording manifest](../configs/real_data_manifest.yaml)

After checksum verification, we converted samples to float64, removed the recording mean and partitioned each clip into consecutive disjoint pairs of 8192-sample segments. We required finite mono data, excluded flat pairs, and dropped incomplete tails. All 114 full pairs passed. Clean denotes the original recording, which can contain biological, vessel and other transient sounds. Each pair uses the first segment as the injection background. The paired reference is its own mean Welch PSD. The adjacent reference is the mean Welch PSD of the second segment. Natural drift was 3.3043 dB, including finite-record Welch variability.

We held the six M3 estimators fixed (periodic Hann, 256 samples, hop 128, 63 frames). The oracle counts frames where taper-weighted injection power exceeds 0.25 times clean record variance. We scored mean absolute binwise dB error over [fs/16, 7fs/16]. This preserves the M3 fractional band at both sample rates. Background RMS uses the same band via a record-length FFT. The M3 conditional Poisson generator places a fixed count of non-overlapping bursts at random. For each positive length we reused the same Gaussian payload across placements within a record, scaled its active-sample RMS to ten times the measured background band RMS, and occupied exactly 256 samples (3.125%). Per-pair provenance includes the realized active INR and whole-record in-band INR. L=0 is an uninjected control.

We averaged within sites, then weighted the six sites and six lengths equally, including the control. Each interval uses 4000 percentile bootstrap draws of six whole sites with replacement, pairing methods, lengths and references within every draw. The summary includes the paired differences against median Welch for both blind corrections.

| Estimator | Paired MAE (dB) | Adjacent MAE (dB) |
|---|---:|---:|
| Mean Welch | 5.6829 | 6.6668 |
| Median Welch | 3.9741 | 4.3890 |
| Median-mean Welch | 3.9668 | 4.3888 |
| Schwock oracle | 3.6163 | 3.9987 |
| Blind MAD | 4.3425 | 4.6552 |
| UTOSF | 3.3572 | 3.9769 |

UTOSF improved on median Welch under both references. Blind MAD increased the average error under both. Six sites and one short excerpt per site limit inference about new deployments. M5 coverage experiments should sample more independent deployments and distinguish interval coverage from these finite-reference fidelity scores.

![Paired spectral error by burst length and per-site gain over median Welch](../results/real-v0.4/real_sensor_comparison.png)

## M5 · Q2 Pointwise 95% CI Coverage on Short Colored AR(2) Records

Each record contains 1024 stationary Gaussian samples (2048-sample filter warm-up). Periodic Hann frames have length 256. Calibration uses 400 independent records per process and testing uses 600 others. Within each split, the three overlaps share records. The peak bin is 204 Hz at 1024 Hz sampling, including the white control. The flat band contains 26 bins from 360 to 460 Hz. Empirical calibration estimates two ratio quantiles **per bin** against the convolved target. Both targets are scored against identical interval endpoints. Calibration is process-specific and assumes access to the model.

![Pointwise peak coverage by overlap, analytical target and interval construction](../results/q2-coverage-v0.5/q2_ci_coverage.png)

### Dependence and smoothing

At 75% overlap the 13 frames yield 7.030 equivalent independent segments. For the narrow resonance, nominal convolved peak coverage was 0.9050 and equivalent-count coverage was 0.9583. This comparison holds the target fixed. Residual coverage error can also reflect the approximate exponential model and finite test sampling. At 95% coverage the binomial standard error for 600 independent test records is about 0.9 percentage points, conditional on fitted limits. Calibration sampling adds uncertainty.

| Process | Peak smoothing, dB (convolved / true) |
|---|---:|
| white | 0.000000 |
| ar2_r080 | -0.017006 |
| ar2_r095 | -0.276962 |

Holding the intervals fixed isolates the change from switching targets. Smoothing lowers the narrow resonant peak. The measured change in two-sided coverage can have either sign depending on which endpoint misses.

### Peak results

Each entry gives true / convolved coverage (%) followed by median interval width (dB). Flat-band entries average per-bin hit rates, with full per-bin results in the archive.

| Process | Overlap | Nominal | Equivalent count | Empirical calibration |
|---|---:|---:|---:|---:|
| white | 0% | 95.67 / 95.67 · 10.743 | 95.67 / 95.67 · 10.743 | 93.50 / 93.50 · 10.431 |
| white | 50% | 93.67 / 93.67 · 9.202 | 93.67 / 93.67 · 9.186 | 92.83 / 92.83 · 9.254 |
| white | 75% | 89.67 / 89.67 · 6.786 | 96.00 / 96.00 · 9.167 | 95.33 / 95.33 · 8.050 |
| ar2_r080 | 0% | 94.83 / 94.83 · 10.743 | 94.83 / 94.83 · 10.743 | 95.33 / 95.50 · 11.100 |
| ar2_r080 | 50% | 94.00 / 94.00 · 9.202 | 94.00 / 94.00 · 9.186 | 94.00 / 94.00 · 9.191 |
| ar2_r080 | 75% | 89.17 / 89.00 · 6.786 | 96.00 / 96.00 · 9.167 | 94.17 / 94.00 · 8.015 |
| ar2_r095 | 0% | 95.33 / 94.83 · 10.743 | 95.33 / 94.83 · 10.743 | 94.83 / 94.50 · 10.442 |
| ar2_r095 | 50% | 95.17 / 94.33 · 9.202 | 95.17 / 94.33 · 9.186 | 93.67 / 93.50 · 8.628 |
| ar2_r095 | 75% | 90.67 / 90.50 · 6.786 | 96.50 / 95.83 · 9.167 | 93.50 / 94.00 · 7.646 |

### Flat results

Each entry gives true / convolved coverage (%) followed by median interval width (dB). Flat-band entries average per-bin hit rates, with full per-bin results in the archive.

| Process | Overlap | Nominal | Equivalent count | Empirical calibration |
|---|---:|---:|---:|---:|
| white | 0% | 95.40 / 95.40 · 10.743 | 95.40 / 95.40 · 10.743 | 94.67 / 94.67 · 10.432 |
| white | 50% | 94.76 / 94.76 · 9.202 | 94.72 / 94.72 · 9.186 | 94.92 / 94.92 · 9.352 |
| white | 75% | 89.38 / 89.38 · 6.786 | 96.34 / 96.34 · 9.167 | 94.51 / 94.51 · 8.050 |
| ar2_r080 | 0% | 95.08 / 95.10 · 10.743 | 95.08 / 95.10 · 10.743 | 94.39 / 94.39 · 10.517 |
| ar2_r080 | 50% | 94.85 / 94.85 · 9.202 | 94.81 / 94.81 · 9.186 | 94.19 / 94.19 · 8.996 |
| ar2_r080 | 75% | 89.29 / 89.31 · 6.786 | 96.79 / 96.79 · 9.167 | 93.90 / 93.91 · 7.982 |
| ar2_r095 | 0% | 94.87 / 94.88 · 10.743 | 94.87 / 94.88 · 10.743 | 94.83 / 94.83 · 10.867 |
| ar2_r095 | 50% | 94.49 / 94.49 · 9.202 | 94.42 / 94.43 · 9.186 | 94.29 / 94.30 · 9.091 |
| ar2_r095 | 75% | 89.22 / 89.21 · 6.786 | 96.40 / 96.40 · 9.167 | 94.44 / 94.44 · 8.041 |

[Full precision](../results/q2-coverage-v0.5/summary.json) · [Study configuration](../configs/m5_q2_coverage.yaml) · [Interval derivation](THEORY.md)
