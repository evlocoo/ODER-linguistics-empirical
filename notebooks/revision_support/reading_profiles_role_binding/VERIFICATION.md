# Reproduction checks

Run `python reproduce_all.py` in this directory to execute both UCL analyses, the role simulation, its variance checks, the independent behavioral and role checks, and the original role witness. All original analysis scripts, plans, input data, and expected results are preserved from the supplied companion.

The runner compares every field in eight reference files. JSON structures, string values, integer counts, and CSV dimensions must match; floating-point values use absolute tolerance 1e-8 and relative tolerance 1e-9. The analysis scripts additionally enforce their original scientific assertions. Small differences in numerical residuals across BLAS implementations are expected; a failed comparison stops the run.

The source notebook calls the same runner and displays the full UCL summaries, simulation table, and comparison report. Its saved outputs are cleared. Generated results and logs belong in ignored `rerun/`, leaving the supplied references unchanged.

## Recorded reproduction

On December 2, 2026, a clean Git checkout was tested on Windows with Python 3.12.16, NumPy 2.3.5, pandas 2.2.3, and SciPy 1.17.0. Both UCL analyses, all role simulation cells, both independent verification programs, the variance validator, and the original numerical witness completed successfully. The computations wrote into ignored run directories. The fresh executed notebook and root validation reports were then saved as reproducibility records.

| Reference | Numerical values compared | Largest absolute difference |
|---|---:|---:|
| Immediate-processing results | 184 | 2.58e-12 |
| Calibration-depth results | 149 | 2.25e-12 |
| Role operating characteristics | 1,404 | 6.94e-18 |
| Role simulation parameters | 50 | 0 |
| Role variance checks | 540 | 4.44e-16 |
| Independent behavioral checks | 30 | 3.83e-12 |
| Independent role checks | 16 | 0 |
| Original role witness | 39 | 0 |

All 2,412 numerical values passed, along with the nonnumerical fields and structures. Differences were consistent with floating-point rounding; no scientific output discrepancy was found. The runner writes the full field-comparison summary to `rerun/comparison.json`.

The UCL runs retained all 54 readers and 166,594 eligible records, using 499 reader-bootstrap draws. The independent reconstruction checked 3,456 coordinates for each observed and generated surface and 144 reduced profiles. The role simulation covered 54 cells with 1,200 experiments per cell (64,800 total); the independent role check added 3,000 null simulations. All supplied assertions passed, including the original witness's 2,916 stationary cases and 1,260 endpoint cases.

Notebook 09 was executed from its distributed source in a fresh kernel through `COMPARE_ONLY = False`, using nbclient 0.11.0, nbformat 5.11.1, and ipykernel 7.4.0. Its saved counterpart is in `notebooks/executed/09_Reading_Profiles_and_Role_Binding_executed.ipynb`. Source and executed cell text are identical. Incidental execution timestamps and the process representation containing local paths are omitted; numerical and tabular outputs are retained.

## Restored materials and additional checks

The same clean checkout ran notebooks 05, 06, and 07 using their packaged inputs. Notebook 06 reproduced its UCL results and diagnostic intervals, including identical sentence assignments. Notebook 07 regenerated and compared all twelve reference JSON files across transfer, items, adjustment, speed, ERP, word-level, and measurement comparisons, including the single-multiplier and oracle analyses. The original UCL protocol remains byte-identical to the supplied archive.

The three-test runner rebuilt speed profiles from word observations and reproduced all six reference outputs: speed, lexical, dependency load, load support, direct load verification, and dependency-load calibration. The original inputs, provenance, licenses, plans, and expected results remain unchanged. The operator checks also rebuilt their aggregate results from the included Natural Stories records and passed their verifier.

The separate frequency check compared all **222 numerical values**. Its maximum absolute difference was **1.0607332e-8 percentage points**, with absolute tolerance 1e-8 and relative tolerance 1e-7. This dedicated tolerance accommodates floating-point differences in the nested residual regressions; displayed estimates and intervals were unchanged. It does not alter the original eight-output tolerance or its 2,412-value comparison.

The separate exploratory reverse comparison uses the profile-plus-pace joint loss as its denominator. It takes the median of the 16 partition-wise signed reductions and repeats the calculation within the original 499 paired reader-bootstrap draws. The flexible result is **−3.38132479% [−19.66739673%, −0.76149151%]**; the linear result is **−3.57485935% [−17.61712694%, 0.19420189%]**. The six numerical estimates plus two design counts matched its separate reference. No original reference output was changed.

`test_verification_guard.py` accepted an unaltered temporary control, changed a floating-point result only in a temporary copy, and confirmed nonzero exit with no PASS report under both `python` and `python -O`. The runner explicitly refuses optimized Python so the scientific assertions cannot be silently disabled.

The final repository-level `verify_release.py` reported **171 PASS, 0 hard failures, and 0 unresolved post-diagnostic artifacts**. All original checks remain in force; the verifier source is unchanged. Source cleanliness, completed execution, and source identity passed for notebooks 05–07 and 09, resolving both missing-notebook and source-identity failures for 09.

### Portability details

The UCL runner now writes `sentence_splits.csv` with explicit LF line endings, preserving its exact assignment check on Windows. Its checksum entry was updated; the protocol text and assignment reference were not changed. Four overlapping ERP input tables differed only in CRLF versus LF encoding; integration retains the supplied archive bytes required by the recorded hashes. Corpus documentation and data whitespace remain verbatim.
