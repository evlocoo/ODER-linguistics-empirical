# Reading profiles and role-binding design

These analyses ask what current-word processing explains about UCL reader profiles, how calibration depth changes prediction, and what a single-probe role-binding experiment could distinguish. The UCL comparisons reuse observed reading times; the role results are synthetic predictions under stipulated assumptions, not participant evidence.

## Run the companion

From this directory, use Python 3.12 in a fresh environment:

```sh
python -m venv .venv
# macOS/Linux: source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python reproduce_all.py
```

The runner calls the supplied scripts with one BLAS thread and compares every field in all eight reference outputs. It requires an empty `rerun/` directory and leaves references untouched. Generated arrays, tables, JSON, logs, and `comparison.json` go into ignored `rerun/`. Choose another empty output directory with `--output PATH`. To compare a completed run again, use `python reproduce_all.py --compare-only`.

All numerical inputs are included in [the UCL input archive](inputs/UCL_Frequency_Sensitivity.zip). Its original data documentation, predictor provenance, code, and license remain inside. No network access is required after dependency installation. The [role witness](inputs/role_witness/verify.py) supplies the early and delayed probabilities. Original licenses and dataset terms apply; see the repository LICENSE and the archive's LICENSE and input README.

## Analysis index

| Analysis | Question and source | Reference output |
|---|---|---|
| Immediate processing | [What do measured coordinates add beyond current-word models?](immediate/README.md) | [Full results](immediate/expected/results.json) |
| Calibration depth | [How does prediction change with observed calibration sentences?](depth/README.md) | [Full results](depth/results.json) |
| Role-binding design | [What can the single-probe experiment distinguish?](role/README.md) | [Operating characteristics](role/operating_characteristics.csv), [variance checks](role/variance_check.csv) |
| Independent checks | [Word-level reconstruction and simulation calibration](verification/README.md) | [Behavioral checks](verification/behavioral_check.json), [role checks](verification/role_check.json) |

The [notebook entry point](../../source/09_Reading_Profiles_and_Role_Binding.ipynb) calls the same runner and displays its results. Install `requirements-notebook.txt` in addition to the scientific dependencies to execute it. Source notebook outputs are cleared; the notebook writes only into `rerun/`.

## Individual commands

From this directory, after setting `OPENBLAS_NUM_THREADS`, `OMP_NUM_THREADS`, and `MKL_NUM_THREADS` to `1`, these are the underlying commands. On PowerShell use `$env:OPENBLAS_NUM_THREADS="1"` (and likewise for the other two); on macOS/Linux use `export OPENBLAS_NUM_THREADS=1`.

```sh
python -c "from pathlib import Path; Path('rerun').mkdir(exist_ok=True)"
python immediate/reproduce.py --archive inputs/UCL_Frequency_Sensitivity.zip --output rerun/immediate
python depth/run.py --inputs inputs/UCL_Frequency_Sensitivity.zip --output rerun/depth.json
python -c "import shutil; shutil.copytree('role', 'rerun/role')"
python rerun/role/simulate.py
python rerun/role/validate.py
python verification/verify_benchmarks.py --input inputs/UCL_Frequency_Sensitivity.zip --immediate-design rerun/immediate/design.npz > rerun/behavioral_check.json
python verification/verify_role.py rerun/role/operating_characteristics.csv > rerun/role_check.json
python inputs/role_witness/verify.py > rerun/role_witness.json
python reproduce_all.py --compare-only
```

Use UTF-8 output redirection; older Windows PowerShell versions may write UTF-16. The cross-platform runner above handles encoding automatically.

## Verification and interpretation

SHA256SUMS verifies the supplied source, inputs, and expected outputs before a run. Comparisons require matching JSON structure, CSV rows and columns, text, and integer counts. Floating-point comparisons use absolute tolerance `1e-8` and relative tolerance `1e-9` to allow numerical-library rounding. Every numerical field is checked, including intervals and independent diagnostic errors. The scripts' own tighter scientific checks also run. See [the reproduction record](VERIFICATION.md) for the tested environment and observed differences.

The plans in `immediate/plan.md`, `depth/protocol.md`, and `role/plan.md` preserve analysis timing, assumptions, and limitations. A dated analysis plan is not public preregistration. The current-word and depth analyses use different baselines, offsets, and denominators; their percentages should not be conflated. The role simulation includes differential on-time completion and does not establish a human loss mechanism or a recruitment recommendation without pilot evidence.
