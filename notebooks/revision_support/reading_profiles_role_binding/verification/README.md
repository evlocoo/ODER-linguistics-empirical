# Independent verification

These checks reproduce the two UCL target constructions from the original word-level responses and test calibration of the prospective role simulation under its stated null. The UCL checks use the three tables prepared in UCL_Frequency_Sensitivity.zip by the [repository setup](../../../../README.md#quick-start-reproduce-the-revision). The only additional UCL input is the archived sentence assignment table in reference/sentence_splits.csv. Its SHA-256 is 28837e6bab527da0c4e239f0e2624c59811e014bb34b7d67b1e86c464e20d9e5.

Run the immediate analysis first to create its design and score arrays. From the parent directory of verification, use the following commands. Replace the two example paths with the locations of the shared companion and the immediate analysis output. These programs require NumPy, pandas and SciPy.

```sh
OPENBLAS_NUM_THREADS=1 python verification/verify_benchmarks.py \
  --input path/to/UCL_Frequency_Sensitivity.zip \
  --immediate-design path/to/immediate-output/design.npz

OPENBLAS_NUM_THREADS=1 python verification/verify_role.py \
  role/operating_characteristics.csv
```

Compare the outputs with behavioral_check.json and role_check.json. The behavioral verifier reconstructs the current-word predictions by directly scoring each word of the target sentences using coefficients fitted on opposite-half observations. It compares every generated and observed profile coordinate and the held-out incremental gains in the point sample and first bootstrap draw. The depth check compares all complete targets and 144 selected reduced profiles with the production implementation and recomputes all five point estimates from explicit held-out predictions. The checks use the reader roster, contrasts and split design specified by the studies.

The role check independently generates 3,000 null datasets at the 160-reader, 80-item design with 20 trials per reader per probe time. It draws on-time completion and accuracy separately and verifies arm balance for every reader and item. It also compares dispersion in all published simulation cells with analytic sampling variances under the specified generator. The interval on rejection probability measures Monte Carlo sampling uncertainty.
