# Spectral estimates and their targets

## 1. Modified periodograms

For a real frame of length $L$, set $U=\sum_n w_n^2$ and $Z_j=\sum_n w_n x_n e^{-2\pi ijn/L}$. The one-sided density is $P_j=c_j|Z_j|^2/(f_s U)$, with $c_j=1$ at DC and at Nyquist for even $L$, and 2 elsewhere. Parseval gives $\sum_j P_j f_s/L=\sum_n w_n^2 x_n^2/U$. The benchmark uses a periodic Hann taper and no detrending. Arithmetic averaging over frames gives mean Welch. A real endpoint has one Gaussian quadrature, so the interior-bin exponential model below does not apply there.

## 2. Finite-sample quantiles

For $K$ independent exponential powers of mean $S$, order their values and set $P_{(0)}=0$. Memorylessness gives independent spacings $P_{(i)}-P_{(i-1)}$ of mean $S/(K-i+1)$. Thus $E[P_{(r)}]/S=H_K-H_{K-r}=\psi(K+1)-\psi(K-r+1)$. Linear interpolation between ranks gives the expectation of the corresponding sample quantile. For the median, average the two central expectations for even $K$, or take the central expectation for odd $K$. Call the resulting factor $\eta_K$. Median Welch reports $\widehat S=M_K/\eta_K$.

For unit-mean inputs write $M_K=\sum_i b_i E_i$, with independent unit exponentials $E_i$. Include $b_i=1/(K-i+1)$ through the lower central rank (the middle rank for odd $K$). For even $K$ add half the next spacing, giving coefficient $1/K$. Hence $\eta_K=\sum b_i$ and $\mathrm{Var}(\widehat S/S)=\sum b_i^2/\eta_K^2$. To invert the exact distribution, regard these spacings as successive exponential holding times of rates $1/b_i$. With transient generator $T$ having negative rates on its diagonal and forward rates on its superdiagonal, the survival probability at $x$ is the first row sum of $\exp(xT)$. Divide its equal-tail quantiles by $\eta_K$ to obtain the pivot quantiles.

## 3. Interleaved median–mean

At half overlap the odd frames have disjoint sample support, as do the even frames. Under white Gaussian input this removes within-group overlap dependence. Colored records can retain dependence across disjoint frames. FINDCHIRP corrects each group's median by its own finite-size factor. Our implementation weights the corrected group medians by their frame counts divided by $K$. The two group estimates share samples across groups. [Allen et al., §VI and Appendix B](https://doi.org/10.1103/PhysRevD.85.122006)

## 4. Upper-tail contamination

If a fraction $p$ of powers lies above the relevant clean order statistic, the mixture CDF there is $(1-p)F_0$. Its $q$ quantile therefore corresponds to clean probability $q/(1-p)$. The code divides the observed sample quantile by the interpolated exponential expectation at that probability with approximately $(1-p)K$ clean frames. For $p\ge1-q$ a finite clean quantile is no longer identified. Numerical caps stabilize the correction while introducing model dependence.

A nonzero injection near the Hann edge can count as contaminated while contributing negligible power. Counting such frames inflates the divisor and depresses the PSD estimate. The M3 energy oracle thresholds taper-weighted injection energy. The blind detector estimates occupancy from the fraction of log frame energies exceeding median plus 2.5 times (median minus lower quartile)/0.6745. Background drift and ubiquitous interference can change this threshold. [Schwock, §4.5](https://hdl.handle.net/1773/47060)

## 5. Censoring and adaptive ranks

For fixed rank $m$, normalized spacings $D_i=(K-i+1)(P_{(i)}-P_{(i-1)})$ are independent exponentials of mean $S$. Their sum through $m$ equals the sum of the first $m$ powers plus $(K-m)P_{(m)}$. This total exposure is complete sufficient for exponential scale under Type-II right censoring (gamma shape $m$). Its average is the unbiased minimum-variance estimate, with variance $S^2/m$.

The project's UTOSF baseline blends these TLOSF averages. At each candidate split it compares upper and lower mean spacings using a gamma-bias-corrected log ratio across interior frequencies. A penalized two-rate likelihood and softmax give weights shared across bins. Multiplying all powers by a constant preserves ratios and weights and scales the output by that constant. Fixed-rank unbiasedness does not carry over to data-dependent weights. The blending rule is a project adaptation. [Anchieta & Buck](https://doi.org/10.1121/10.0042444)

## 6. Colored spectra, overlap and coverage

Write $A(z)=1+a_1z+a_2z^2$. For stationary AR(2) driven by white innovations of variance $\sigma^2$, $S_j=c_j\sigma^2/(f_s|A(e^{-2\pi ij/L})|^2)$. Yule–Walker gives $\gamma_1=-a_1\gamma_0/(1+a_2)$, $\gamma_h=-a_1\gamma_{h-1}-a_2\gamma_{h-2}$ for $h\ge2$, and $\gamma_0+a_1\gamma_1+a_2\gamma_2=\sigma^2$. Substitution fixes the variance and every subsequent lag.

Expanding $E|Z_j|^2$ as a double sum and grouping index pairs by lag gives $S_{conv,j}=c_j\sum_h\gamma_{|h|}R_w(h)e^{-2\pi ijh/L}/(f_s U)$ with $R_w(h)=\sum_n w_n w_{n+h}$ over shared support. This is an exact expectation for a single modified periodogram, hence for mean Welch. It supplies a finite-window scale against which to evaluate the median. [Astfalck et al., Theorem 1](https://doi.org/10.1093/biomet/asae033)

For hop $d$, $K_{eff}=K/[1+2\sum_{m=1}^{K-1}(1-m/K)(R_w(md)/U)^2]$. This expresses the overlap variance penalty as an equivalent count. For median intervals we approximate the pivot by linearly interpolating the **normalized quantiles** from §2 between the neighboring integer effective counts. The observed estimate always uses its actual $K$. This interpolation is a benchmark choice. Effective count can increase with overlap at fixed record length even as its fraction of the available frames falls. [Schwock & Abadi, §3, Eq. 26](https://arxiv.org/pdf/2010.11444v2)

Given pivot limits $(l,u)$, report $[\widehat S/u,\widehat S/l]$. Empirical limits are binwise quantiles of $\widehat S/S_{conv}$ on independent calibration records within each process and overlap. Freeze the limits and score the same test intervals against both targets. Flat-band coverage averages pointwise hit fractions across bins. Width is the median of $10\log_{10}(u/l)$ over scored record-bin pairs. Intervals are pointwise.

## 7. Errors and paired comparisons

For each scored bin use $e_j=10\log_{10}(\widehat S_j/S_{ref,j})$. Band MAE averages $|e_j|$ and signed bias averages $e_j$. Occupancy error is $|\hat p-p|$. A paired gap subtracts the second condition's score from the first on the same record before averaging. Pilot prediction gain subtracts the occupancy model's absolute prediction error from the duty-only baseline's. Bootstrap percentiles resample entire paired units (records for synthetic experiments, sites for M4). Hydrophone references are themselves finite-record estimates. Coverage instead counts how often an analytical target falls within a random interval across independent test records.
