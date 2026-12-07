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
