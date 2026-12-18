# Predicting how a reader's timing changes across texts

Two readers can slow by the same amount at the first and last measured word positions yet differ in the middle. These three follow-ups ask what carries that difference, how it relates to usual reading speed, and whether the same reader's response to syntactic load recurs across stories. The analyses use the previously examined UCL and Natural Stories records. Each study directory contains the specification fixed before its new outcomes were examined. The files preserve when each specification was recorded.

## Reproduce the results

From the empirical companion directory, prepare the UCL inputs and dependencies using the [quick start](../../../README.md#quick-start-reproduce-the-revision). Then open `notebooks/revision_support/reading_three_tests/` and run:

```sh
python reproduce.py
```

The command runs offline, checks the file fingerprints, rebuilds the analyses and compares every result with the archived JSON in [expected](expected/). It writes the verified files to `results/`. Use `--output DIRECTORY` for a different destination. The temporary directory holds the Natural Stories word-pair design during execution.

| Question | Main result file | What the comparison measures |
|---|---|---|
| Does lexical or positional information carry the profile? | `lexical.json` | Uses the same observed word pairs to estimate lexical and positional components. The primary comparison predicts one shared target. The other comparisons ask how much the second coordinate helps predict each component's own profile. |
| What does the middle position tell us once we know a reader's usual speed? | `speed.json` | Estimates usual speed on 72 separate sentences and builds timing profiles on the other 289. Each held-out reader's opposite-half profile is the target. Adding curvature to speed and endpoint displacement tests what the middle position contributes. |
| Does a reader's timing response to dependency load recur across stories? | `load.json` | Estimates how the slope relating focal-word surprisal to word reading time changes with dependency integration distance. It tests whether the reader's two timing contrasts improve prediction on other stories, with mean speed, ordinary surprisal shape, mean interaction and main load slopes already included. |

The three studies draw their uncertainty intervals by resampling readers. They condition on the observed materials and partitions. The lexical and dependency outputs express reductions as fractions. The speed output gives percent reductions and percentage-point differences.

## Inputs and checks

The UCL analyses begin with the publisher's word observations and participant metadata. The original sentence assignments and fixed word-surprisal scores accompany them. The runner reconstructs the speed design from those records and checks all profile coordinates, reader IDs and calibration sentences against the earlier study. The lexical comparison reconstructs the earlier exact, covariate-aligned and residual results before reporting the block comparisons. The [predictor metadata](external/ucl/inputs/predictor_provenance.json) are included. After [UCL setup](../../../README.md#quick-start-reproduce-the-revision), the publisher's data dictionary is available in `external/ucl/inputs/README.txt`. [Frank et al. (2013)](https://doi.org/10.3758/s13428-012-0313-y)

Natural Stories uses the corpus's processed reading-time table, displayed words, GPT-3 token probabilities and aligned dependencies. The original companion supplies the reader stratum, story partitions and versioned token-alignment function. The runner rebuilds exact same-sentence word pairs, checks profile fits and held-out errors against direct least squares, and runs a simulation that injects known amounts of reader-specific shape into synthetic word responses under the same design. The coverage, regression checks and calibration are in `load_support.json`, `load_verification.json` and `calibration.json`. The dependencies are a word-level measure of integration distance. The calibration describes sensitivity under its stated noise assumptions. [Natural Stories corpus](https://github.com/languageMIT/naturalstories) · [Original empirical companion, v1.0.0](https://doi.org/10.5281/zenodo.22348751)

The data files retain their original names. [SHA256SUMS.txt](SHA256SUMS.txt) identifies the exact bytes used. [Source map](SOURCES.md)
