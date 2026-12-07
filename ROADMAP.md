# Research milestones

| Milestone | Status | Deliverable |
| --- | --- | --- |
| M1 · Reproducible pilot | Complete | Isolated Python package, paired generator, immutable Round-1 records and independent spectral reconstruction. |
| M2 · Prior baselines | Complete locally (v0.1.0) | Five estimators, locked blind detector, paired CIs, cross-platform CI definition and archived benchmark. |
| M3 · Stress matrix | Planned | Register noise color, interference amplitude, duty, window and overlap sweeps. Compare UTOSF and expose provenance and leakage checks through an audit CLI. |
| M4 · Sensor validation | Planned | Evaluate semi-synthetic bursts on real sensor backgrounds, with device- or session-level splits and documented data permissions. |
| M5 · Q2 coverage | Planned | Evaluate interval coverage across registered regimes, publish THEORY.md and obtain human literature sign-off before submission. |

## M2 detector selection

AI-run comparison on the Round-1 train (48 seeds) and validation (32 seeds) ranges, using all eight M2 lengths. The table gives train / validation pairs. Occupancy error and spectral MAE average the positive lengths equally. The last two columns use clean controls only. All four candidates met the clean gates (false positives <3%, absolute signed error ≤0.30 dB).

| Log-energy scale | Threshold | Occupancy MAE | Band MAE (dB) | False-positive rate (%) | Signed bias (dB) |
|---|---:|---:|---:|---:|---:|
| MAD × 1.4826 | 2.5 | .4047 / .4041 | 1.8998 / 1.8864 | .86 / 1.24 | −.129 / −.131 |
| MAD × 1.4826 | 3.0 | .4094 / .4098 | 1.9012 / 1.8845 | .30 / .35 | −.094 / −.075 |
| (median − Q25) / .6745 | 2.5 | .3974 / .3952 | 1.9010 / 1.8866 | 1.36 / 2.03 | −.162 / −.184 |
| (median − Q25) / .6745 | 3.0 | .4036 / .4017 | 1.9132 / 1.8992 | .40 / 1.04 | −.100 / −.119 |

Locked the third row before test evaluation for its lowest occupancy MAE on both development splits. M2 reuses the historical Round-1 seed ranges. An independently registered M3 replication needs fresh seeds.
