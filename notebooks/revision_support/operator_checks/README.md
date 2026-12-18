# Operator checks for the revised empirical analysis

`checks.py` rebuilds the matched clipping and exact displayed-word sensitivity analyses in Natural Stories and tests participant pairing using the native and three-bin ERP measures. `results.json` contains aggregate outputs from the checked run.

## Reproduce

Use Python 3.11 or later, NumPy and pandas. The checked run used Python 3.12, NumPy 2.3.5 and pandas 2.2.3.

From the empirical companion directory, use the included release tables and [Natural Stories inputs](../reading_three_tests/data/naturalstories/). The first command verifies the corpus fingerprints and writes a new result. It reads the alignment code from the included, checksum-pinned historical copy of Notebook 02. The second compares it with the saved reference.

```sh
python -c "from pathlib import Path; Path('notebooks/reproduced').mkdir(exist_ok=True)"
python notebooks/revision_support/operator_checks/checks.py --release . --corpus notebooks/revision_support/reading_three_tests/data/naturalstories --output notebooks/reproduced/operator_checks.json
python notebooks/revision_support/operator_checks/verify.py notebooks/reproduced/operator_checks.json
```

The checker also accepts paths to separately acquired copies of the [original empirical release](https://doi.org/10.5281/zenodo.22348751) and the [Natural Stories corpus](https://github.com/languageMIT/naturalstories) through `--release` and `--corpus`.

| Natural Stories input | SHA-256 |
|---|---|
| `naturalstories_RTS/processed_RTs.tsv` | `208ee6c451f3827734d5b2de32b91e2cf3bd76aa177c412cb426373fa7d50b22` |
| `naturalstories_RTS/all_stories.tok` | `0e4e9bd4708aaa01d8bea342696bb83cedff679c09184545483f6f3f4ba8aca3` |
| `probs/all_stories_gpt3.csv` | `6ccee02c20a688d5f7e69a023025d725e8fb06d87e2c7f997b399384c200a0ad` |

## What each check computes

**Matched clipping.** Starting from the released signed profile registry, the analysis computes all three allocation pairs under both reading-time transforms. It repeats the same computation after flooring negative input slopes at zero. It holds the 96 readers, 125 scored partitions, formulas, directions and 2,000 archived Poisson reader-weight assignments fixed. The clipped-minus-original difference in the family median was +.00725, with paired 95% interval [−.00644, .01767]. The difference is calculated within each bootstrap draw.

**Exact displayed-word offsets.** The script extracts three word-alignment functions from the fingerprint-checked release notebook and reconstructs the lag slopes from the corpus. It applies the inclusive 80–3,000 ms filter. Retained-observation lags advance by one or two surviving records within the same reader and story. Exact offsets require a surviving response at the specified displayed-word position. Each numerator uses the covariance of the available pairs. The variance denominator uses all finite focal surprisal observations in the reader’s partition half. The retained-observation reconstruction reproduces the released 144,000 signed slope values with maximum absolute error below 2 × 10⁻¹³.

For the clipped concentration family, all 180 readers enter the eligibility calculation. An unsupported slope contributes zero in that historical construction. A reader needs positive clipped mass for both transforms and both sides. P001 has 19 eligible readers under both lag definitions, below the minimum of 30. Intersecting the other 125 partitions yields 96 readers with retained lags and 99 with exact offsets. For the signed family, unsupported slopes remain missing. Starting from the registered 96 readers and requiring every slope to be finite leaves 95 under exact offsets. The 96-reader clipped comparison keeps the original membership fixed.

Within each reported sample, the script uses 2,000 Poisson reader draws (seed 2026071262) and 5,000 shared localization-side reader permutations (seed 2026071261). In the 95-reader signed check, draws are generated on the eligible readers. The family statistic averages the two directional correlations in Fisher space for each partition and specification, then reports the median on the correlation scale. The percentile intervals resample readers conditional on the observed stories. The exact-word comparisons are sensitivities to the indexing and eligibility rules.

**Intact-half ERP pairing.** The script reads the archived rectified and unrectified participant measures and the published 5,000 participant mappings. The historical test moves localization in both directional pairs. The intact-half test instead moves timing and localization from half B together, retaining its internal association. Both use the published symmetric Fisher statistic and the one-sided correction (exceedances + 1)/5,001. Intact-half probabilities were .0016 and .0020 at native and three-bin resolution on rectified profiles, and .0084 and .0098 on unrectified profiles. These calculations start from released participant-level features. The companion notebook separately tests quantizing the native peak itself.

This directory contains the check and verification scripts, aggregate results and these instructions. Elsewhere the companion includes attributed Natural Stories reading records and released participant-level ERP measures. See [sources and terms](../../../SOURCES.md).
