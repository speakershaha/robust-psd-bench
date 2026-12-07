# Research milestones

| Milestone | Status | Deliverable |
| --- | --- | --- |
| M1 · Reproducible pilot | Complete | Isolated Python package, paired generator, immutable Round-1 records and independent spectral reconstruction. |
| M2 · Prior baselines | Complete locally (v0.1.0) | Five estimators, locked blind detector, paired CIs, cross-platform CI definition and archived benchmark. |
| M3 · Stress matrix | Complete locally (v0.3.0) | Colored backgrounds, random arrivals, blind UTOSF, duty × INR grid, matched support masks and claim audit. [Report](docs/REPORT.md) |
| M4 · Sensor validation | Complete locally (v0.4.0) | Six SanctSound hydrophone sites, paired and adjacent references, station bootstrap and verified CC0 provenance. |
| M5 · Q2 coverage | Complete locally (v0.5.0) | Short-record CI coverage, analytical targets, theory and citation metadata. Human review pending. |

Phase 1 (M1–M2) and Phase 2 (M3–M5) are complete locally. Phase 3 (v1.0) is optional future work: independent deployment replication after author review.

## M2 detector selection

AI-run comparison on the Round-1 train (48 seeds) and validation (32 seeds) ranges, using all eight M2 lengths. The table gives train / validation pairs. Occupancy error and spectral MAE average the positive lengths equally. The last two columns use clean controls only. All four candidates met the clean gates (false positives <3%, absolute signed error ≤0.30 dB).

| Log-energy scale | Threshold | Occupancy MAE | Band MAE (dB) | False-positive rate (%) | Signed bias (dB) |
|---|---:|---:|---:|---:|---:|
| MAD × 1.4826 | 2.5 | .4047 / .4041 | 1.8998 / 1.8864 | .86 / 1.24 | −.129 / −.131 |
| MAD × 1.4826 | 3.0 | .4094 / .4098 | 1.9012 / 1.8845 | .30 / .35 | −.094 / −.075 |
| (median − Q25) / .6745 | 2.5 | .3974 / .3952 | 1.9010 / 1.8866 | 1.36 / 2.03 | −.162 / −.184 |
| (median − Q25) / .6745 | 3.0 | .4036 / .4017 | 1.9132 / 1.8992 | .40 / 1.04 | −.100 / −.119 |

Locked the third row before test evaluation for its lowest occupancy MAE on both development splits. M2 reuses the historical Round-1 seed ranges. An independently registered M3 replication needs fresh seeds.
