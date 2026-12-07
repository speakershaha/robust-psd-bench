# Contributing

Use Python 3.11+ and a virtual environment. From the repository root run:

```sh
python -m pip install -e ".[dev]"
python -m pytest -v
python -m ruff check src tests scripts
rpsd verify results/pilot-01 --config configs/round01_pilot.json
rpsd coverage configs/m5_q2_smoke.yaml --output runs/q2-smoke
rpsd audit configs/report_claims.yaml
```

Write replications to fresh directories. Preserve archived inputs and outputs. Choose estimators and thresholds on training/validation records, lock them before testing, and fit interval multipliers on calibration records alone. Keep paired conditions together when resampling. Keep oracle inputs outside blind interfaces. Record seeds and config with each archive, and bind new headline numbers to artifacts in the claim manifest. Human reviewers record their own sign-off in the literature checklist.
