# Reproduction checks

Run `python reproduce_all.py` in this directory to execute both UCL analyses, the role simulation, its variance checks, the independent behavioral and role checks, and the original role witness. All original analysis scripts, plans, input data, and expected results are preserved from the supplied companion.

The runner compares every field in eight reference files. JSON structures, string values, integer counts, and CSV dimensions must match; floating-point values use absolute tolerance 1e-8 and relative tolerance 1e-9. The analysis scripts additionally enforce their original scientific assertions. Small differences in numerical residuals across BLAS implementations are expected; a failed comparison stops the run.

The source notebook calls the same runner and displays the full UCL summaries, simulation table, and comparison report. Its saved outputs are cleared. Generated results and logs belong in ignored `rerun/`, leaving the supplied references unchanged.

## Recorded reproduction

On December 1, 2026, a clean Git checkout was tested on Windows with Python 3.12.16, NumPy 2.3.5, pandas 2.2.3, and SciPy 1.17.0. Both UCL analyses, all role simulation cells, both independent verification programs, the variance validator, and the original numerical witness completed successfully. The run left tracked files unchanged.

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

The notebook was also executed in a fresh Python kernel with `COMPARE_ONLY = True` against that completed clean run, using nbclient 0.10.2, nbformat 5.10.4, and ipykernel 6.29.5. Its comparison and display cells completed successfully. The distributed source retains `COMPARE_ONLY = False` and empty saved outputs so a first run performs the calculations.
