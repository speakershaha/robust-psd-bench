# 首轮文献核查 · 2026-12-01（北京时间）

研究对象是从带瞬态干扰的传感器时间序列估计平稳背景的功率谱。初筛纳入讨论窗分段、分位数谱、异常周期图比例、等效独立窗数或窗平滑偏差的原始方法研究。应用论文须给出估计器与数据条件。排除商用教程、只泛谈抗噪的模型和复述论文的聚合页。此次是英语定向检索，包含期刊、会议、学位论文与作者预印本；同一工作的预印本和发表版合并。没有把未检出当作新颖性证明。

## 实际核对的正文

|编号|元数据已核对|正文已取得及具体论断已核对的位置|对候选的影响|
|---|---|---|---|
|A|Bruce Allen, Warren G. Anderson, Patrick R. Brady, Duncan A. Brown, Jolien D. E. Creighton. *FINDCHIRP: An algorithm for detection of gravitational waves from inspiraling compact binaries*. 2012，Physical Review D 85, 122006。|APS 正文 VI 节和附录 B 区分均值、偏差修正的逐频中位数、交错分组的 median–mean。|抗单次强瞬态的中位数基线已有成熟先例。[发表记录](https://doi.org/10.1103/PhysRevD.85.122006) · [正文](https://journals.aps.org/prd/pdf/10.1103/PhysRevD.85.122006)|
|B|Felix Schwock, Shima Abadi. *Statistical Properties of a Modified Welch Method That Uses Sample Percentiles*. ICASSP 2021，5165–5169。arXiv 首版 2020，读 v2。|第 3 节讨论分位数的有限样本偏差、方差及等效窗数，式 (26) 处理重叠；第 4 节包含白高斯噪声、1024 点 Hann、50% 重叠仿真。|Q1 已有基础理论，Q2 不能把重叠修正本身当作贡献。[会议 DOI](https://doi.org/10.1109/ICASSP39728.2021.9415074) · [作者全文](https://arxiv.org/pdf/2010.11444v2)|
|C|Felix Schwock. *Statistical Analysis of Wind- and Rain-generated Ocean Ambient Noise in the Northeast Pacific Continental Margin*. 华盛顿大学，2021，电气工程硕士学位论文。|4.1 节图 4.1 的声学干扰实例，4.5 节图 4.7 和式 (4.12) 讨论给定受污染周期图比例时的分位数偏差及修正。|Q1 最接近的先例。后续必须直接与这一修正比较；本轮只能增加在固定采样点占比、固定总能量下的配对量化证据。[机构永久记录](https://hdl.handle.net/1773/47060) · [大学全文](https://digital.lib.washington.edu/researchworks/bitstream/handle/1773/47060/Schwock_washington_0250O_22577.pdf?sequence=1)|
|D|David Campos Anchieta, John R. Buck. *Power spectral density estimation via universal truncated order statistics filtering*. JASA 159(3), 1999–2008，2026。预印本 v1 为 2025。|读作者预印本第 III、IV 节；自适应混合多个秩，第 IV 节改变异常概率，另给出实际水听器数据。正式版元数据由 PubMed 和 DOI 对照。|异常率变化下的自适应选秩已有人做；当前提问集中于原始时间轴如何映射到窗级污染。正式版逐段差异未核对。[期刊 DOI](https://doi.org/10.1121/10.0042444) · [发表记录](https://pubmed.ncbi.nlm.nih.gov/41790009/) · [所读全文](https://arxiv.org/html/2509.16359v1)|
|E|Lachlan C. Astfalck, Adam M. Sykulski, Edward J. Cripps. *Debiasing Welch’s method for spectral density estimation*. Biometrika 111(4), 1313–1329，2024。|机构开放正文第 2 节定理 1 与注 1、第 3.1 节；固定窗长下窗谱卷积会引入偏差，作者构造经偏置处理的基函数校正均值 Welch。|Q2 要区分重叠造成的不确定性估计偏差与有色谱被窗平滑造成的目标偏差；该文讨论均值估计，外推至中位数需验证。[发表记录](https://doi.org/10.1093/biomet/asae033) · [所读全文](https://spiral.imperial.ac.uk/server/api/core/bitstreams/d63ed9c7-28c7-47ab-9924-89f15d7523d6/content)|

表中 5 项均为 AI 核对，均**尚未人工复核**。“正文已取得”指实际访问并阅读相关段落，仓库只存定位与摘要性笔记。D 的期刊 DOI 页面在当前网页工具打开失败，E 的出版平台一次重定向失败，分别改读作者版本和机构全文。AB 的实证与统计背景不同，C 是同一作者对 B 相关工作的扩展，不作为独立重复证据。

## 检索轨迹与覆盖

通用网页索引定位原始来源，所读平台包括 arXiv、APS、UW、Imperial；PubMed 用于核对 D 的发表状态。以下为实际英文查询，保留检索时的不规范措辞。OpenAlex 程序检索为单独入口，每式最多保存 5 条；原始结果含排名与执行日期。Crossref 的 DOI 定点核验与检索命中数分别记录。没有进行 Web of Science 或 Scopus 的登录态查全，也未覆盖中文学位论文、专利或所有引用本研究的文章。

1. `quantile based spectral estimation robust Welch median periodograms Schwock Abadi bias confidence interval impulsive arxiv overlap`
2. `median Welch power spectra gravitational waves detector characterization transient glitches median mean power spectral density FINDCHIRP Allen median periodograms overlap full text`
3. `robust Welch median power spectral density transient bursts overlapping windows impulsive contamination robust spectral estimate burst duration median threshold periodogram`
4. `"Power Spectral Density Estimation via Universal Truncated Order Statistics Filtering" DOI Buck Anchieta journal IEEE 2026`
5. `Welch percentile confidence intervals overlapping segments equivalent degrees freedom coverage finite sample quantile autocorrelation AR noise median Schwock PSD`
6. `spectral density median Welch transient duration fixed duty cycle burst fragmentation quantile overlap time sample contamination hydrophone median periodogram Welch outlier fraction pings PSD Schwock transient correction signal noise`
7. `"robust power spectral density estimation" truncated linear order statistics filter authors DOI spectral estimator Anchieta Buck burst window other similar median Welch impulse duration fixed duty cycle`
8. `"Debiasing Welch’s method" Guillaumin Astfalck Sykulski arxiv finite sample taper convolution 2024 doi spectral curvature`

只把能定位到正文的技术论断用于筛选。通用索引采用排名截断，未返回总体命中数。继续判断独立贡献时，优先追溯 C 的式 (4.12)、D 的固定秩与混合秩基线，并搜索窗口污染占比和间歇占空比分离的实验。

本机的 arXiv 标题检索返回 4 行（3 式，各自为 1、1、2 行）；Crossref 的题名/书目检索返回 15 行。两源返回集有重叠，且含低相关题名，这些行不等于纳入论文数。OpenAlex 首式被限流，另外两式随即停止。精确语法、数据库返回的原始排名与调阅日期见[查询配置](../workbench/config/queries.json)、[arXiv 记录](../evidence/arxiv-01)、[Crossref 记录](../evidence/crossref-01)与[限流记录](../evidence/openalex-01/provider.log)。

## Literature-to-Code Cross-Reference Table

Paths are relative to `src/robust_psd/`. Section numbers refer to [THEORY.md](THEORY.md).

| Paper | Implemented connection | Theory |
|---|---|---|
| A · Allen et al. | `estimators/welch.py:median_bias_factor`, `estimators/baselines.py:MedianMeanWelchEstimator.estimate` | §§2–3 |
| B · Schwock & Abadi | `estimators/baselines.py:quantile_bias_factor`, `coverage.py:equivalent_dof`, `coverage.py:_limits` | §§2, 6 |
| C · Schwock | `estimators/baselines.py:_correct`, `BlindMadSchwockWelchEstimator.estimate` in the same file | §4 |
| D · Anchieta & Buck | `estimators/utosf.py:tlosf_psd`, `UTOSFWelchEstimator.estimate` in the same file (project-specific rank blending) | §5 |
| E · Astfalck et al. | `coverage.py:ar2_autocovariance`, `coverage.py:window_convolved_psd` | §6 |

## Human Sign-Off Checklist

Before public release or professor outreach, the author should verify each item against the indicated primary text.

- [ ] A — Verify the finite-sample median factors and interleaved group sizes and weights against Appendix B and §VI.
- [ ] B — Verify Eq. 26, half-EDOF units and the boundary between the paper's overlap heuristic and our fractional-count quantile interpolation.
- [ ] C — Check Eq. 4.12, upper-tail separation and the breakdown boundary against our capped correction.
- [ ] D — Compare the published censoring and adaptive weighting derivations with the preprint and the project's custom likelihood blend. Confirm edition and citation.
- [ ] E — Check Theorem 1, taper normalization, frequency units and one-sided endpoints. Confirm its expectation applies to mean periodograms.
