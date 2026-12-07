# robust-psd-bench

A benchmark for robust background power spectral density estimation under
intermittent interference. The Round-1 pilot compares mean and bias-corrected
median Welch on paired white-noise traces with equal interference duty and energy.

## Install and reproduce

From the repository root, create a Python 3.11+ virtual environment and install the
benchmark. The commands below use PowerShell.

```powershell
python -m venv .venv
& .\.venv\Scripts\python.exe -m pip install -e '.[dev]'
$rpsd = '.\.venv\Scripts\rpsd.exe'
& $rpsd analyze results/pilot-01
& $rpsd verify results/pilot-01
& $rpsd run configs/round01_pilot.json --output runs/replay-01
& $rpsd plot runs/replay-01 --output runs/replay-01/geometry.png
& .\.venv\Scripts\python.exe -m pytest -v
```

Use the path to your Python interpreter if `python` resolves to a Store shortcut.
The replay requires a new output directory. `analyze` recomputes the diagnostic and
summary from the CSV. `verify` reconstructs the exemplar spectra independently
using NumPy FFTs and exponential order statistics. Both commands accept
`--config` and default to `configs/round01_pilot.json` relative to the working
directory. `analyze --plot PATH` also renders the recomputed summary.

[Protocol](docs/protocol.md) · [Round-1 findings](docs/round-01.md) ·
[Immutable benchmark archive](results/pilot-01/) · [Optional AI workbench](workbench/)
