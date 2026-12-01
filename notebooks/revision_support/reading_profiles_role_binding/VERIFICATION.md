# Reproduction checks

Run `python reproduce_all.py` in this directory to execute both UCL analyses, the role simulation, its variance checks, the independent behavioral and role checks, and the original role witness. All original analysis scripts, plans, input data, and expected results are preserved from the supplied companion.

The runner compares every field in eight reference files. JSON structures, string values, integer counts, and CSV dimensions must match; floating-point values use absolute tolerance 1e-8 and relative tolerance 1e-9. The analysis scripts additionally enforce their original scientific assertions. Small differences in numerical residuals across BLAS implementations are expected; a failed comparison stops the run.

The source notebook calls the same runner and displays the full UCL summaries, simulation table, and comparison report. Its saved outputs are cleared. Generated results and logs belong in ignored `rerun/`, leaving the supplied references unchanged.
