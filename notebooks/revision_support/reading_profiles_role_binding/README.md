# Reading profiles and role-binding design

These analyses ask what current-word processing explains about UCL reader profiles, how calibration depth changes prediction, and what a single-probe role-binding experiment could distinguish. The UCL comparisons reuse observed reading times; the role results are synthetic predictions under stipulated assumptions, not participant evidence.

[Notebook 09](../../executed/09_Reading_Profiles_and_Role_Binding_executed.ipynb) pairs the simulation with [analytical checks on reporting and preparation](../timing/README.md). The standalone command below reproduces the original comparison.

## Run the companion

Use Python 3.12. First prepare dependencies and the UCL inputs once using the [empirical companion quick start](../../../README.md#quick-start-reproduce-the-revision). Setup builds the local `inputs/UCL_Frequency_Sensitivity.zip` from the verified publisher supplement, numerical predictors, and the supplied [frequency code and references](inputs/UCL_Frequency_Code_and_Reference.zip).

Open `notebooks/revision_support/reading_profiles_role_binding/` from the empirical companion directory. The default `rerun/` directory must be absent or empty. If it already contains results, select another empty directory with `--output PATH`.

```sh
python reproduce_all.py
```

The runner works offline after setup, uses one BLAS thread, and compares every field in eight reference outputs. It writes arrays, tables, JSON, logs, and `comparison.json` to the output directory. To check a completed default run again, use `python reproduce_all.py --compare-only`. The [role witness](inputs/role_witness/verify.py) supplies the early and delayed probabilities.

## Analysis index

| Analysis | Question and source | Reference output |
|---|---|---|
| Immediate processing | [What do measured coordinates add beyond current-word models?](immediate/README.md) | [Full results](immediate/expected/results.json) |
| Calibration depth | [How does prediction change with observed calibration sentences?](depth/README.md) | [Full results](depth/results.json) |
| Role-binding design | [What can the single-probe experiment distinguish?](role/README.md) | [Operating characteristics](role/operating_characteristics.csv), [variance checks](role/variance_check.csv) |
| Independent checks | [Word-level reconstruction and simulation calibration](verification/README.md) | [Behavioral checks](verification/behavioral_check.json), [role checks](verification/role_check.json) |

The [notebook entry point](../../source/09_Reading_Profiles_and_Role_Binding.ipynb) calls the same runner and displays selected results. Use the [revision requirements](../requirements.txt). The original analyses write to `rerun/` and the separate reporting calculations write to `notebooks/reproduced/timing/` under the companion root.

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

## Additional comparisons

After the full run, use `python verify_frequency.py` for the separate 222-value frequency-sensitivity check and `python reverse_prediction.py` for the exploratory reverse comparison from the saved immediate-model losses. Their results go to `rerun/frequency/` and `rerun/reverse_prediction.json`. The latter uses measured displacement, curvature, and pace as its denominator: flexible −3.38% [−19.67%, −0.76%], linear −3.57% [−17.62%, 0.19%]. Negative values mean greater held-out error after adding current-word predictions. Both additions are separate from the eight original reference comparisons.

Run `python test_verification_guard.py` to verify that a deliberately corrupted temporary result is rejected under both ordinary Python and `python -O`. The runner explicitly refuses optimization because the supplied scientific scripts use assertions. Reference files are never modified by this test.

The frequency comparator uses absolute tolerance `1e-8` and relative tolerance `1e-7`; these apply only to the separate frequency check. The original eight-output comparison retains its original tolerances. For a fresh full notebook execution and a saved reading copy, run `python notebooks/execute_09.py` from the repository root.
