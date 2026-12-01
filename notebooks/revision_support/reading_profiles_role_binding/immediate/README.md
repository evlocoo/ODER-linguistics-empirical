# Immediate word processing and the prediction of UCL reader profiles

The analysis asks whether a reader's measured three-position profile predicts that same reader on other sentences after accounting for how the reader responds to the word currently on screen. All comparisons are exploratory and reuse UCL outcomes examined in earlier studies. The design for this comparison was fixed before computing its new results and is recorded in plan.md.

## Reproduction

Use Python 3.12 with NumPy 2.3.5 and pandas 2.2.3. The required reference archive is UCL_Frequency_Sensitivity.zip (SHA-256 25aa72b74e284ab40ee09b7e8d4b1264ebf6b604c9ac8e6c1072ca1d25f93d6c). It supplies the word-level reading times and participant metadata from Frank et al. (2013), the displayed-word DistilGPT-2 surprisals, external English Zipf frequencies from wordfreq 3.1.1, and the original sentence, fold and profile routines. Processing runs offline.

```sh
python reproduce.py --archive /path/to/UCL_Frequency_Sensitivity.zip --output run
```

Compare run/results.json with expected/results.json. The numerical values should agree to rounding across supported BLAS implementations. The script also writes design.npz with reader IDs, assignments, reader folds, measured and generated profiles. In that file the second axis of each generated array denotes the calibration half; its predictions refer to the opposite half. The scores files contain refitted reader losses and bootstrap summaries.

## Measurements and comparisons

Fifty-four accuracy-qualified native English readers contributed 166,594 eligible reading times for 361 sentences. On each calibration half, the primary word-level model regresses each reader's log reading times on an intercept, spline terms for current-word length, external frequency, contextual surprisal and relative position, a final-word indicator, and the length-by-frequency and frequency-by-surprisal interactions. The simpler model uses linear main effects. Both use length in displayed characters including punctuation. Each predicts log times for the same reader on a disjoint sentence set. The target's actual word sequence and observed eligibility mask supply the current, next-word and second-next-word pairings. Effects of the focal word on the following words are absent from the word-level model by construction.

The endpoint contrast D is the last slope minus the first, divided by the square root of two. The middle-position curvature contrast C is the sum of the endpoints minus twice the middle slope, divided by the square root of six. Each slope uses its pair-specific covariance with focal-word surprisal and the focal-surprisal variance across the full eligible half. A mapping estimated on other readers uses the two generated target coordinates and the held-out reader's mean calibration log time. The augmented mapping also uses the two measured calibration coordinates. Both use precisely the same calibration observations. Other readers' outcomes on the target sentence set are available to both mappings during fitting. The evaluated reader's target times enter scoring, and their realized inclusion under the original reading-time filter determines the shared measurement support.

Sixteen complementary sentence partitions, both directions and five repetitions of five reader folds are shared across models. The joint loss sums squared errors in training-reader standard deviation units for both target coordinates. The summary is the median of the sixteen partition-level percentage reductions in held-out error. Reader-bootstrap intervals use 499 paired draws with all population mappings and target standardizations refitted. The target sentences, retention masks and folds are held fixed. Each reader's word-level regression depends only on their calibration words, so resampling a reader intact leaves that reader's fitted word coefficients unchanged.

## Results

| Training comparison | Both target coordinates | Endpoint displacement | Middle-position curvature |
| --- | ---: | ---: | ---: |
| Flexible immediate-only predictor vs. training-reader mean | 16.76% [−4.46, 30.84] | 40.90% [11.80, 55.97] | −6.31% [−31.39, 9.82] |
| Adding measured coordinates to the flexible predictor | 24.26% [5.34, 37.51] | 12.84% [−10.93, 24.10] | 33.79% [6.12, 52.32] |
| Linear immediate-only predictor vs. training-reader mean | 23.14% [1.67, 35.62] | 46.24% [15.19, 60.33] | 2.39% [−21.74, 19.38] |
| Adding measured coordinates to the linear predictor | 19.39% [1.41, 31.75] | 8.98% [−14.45, 19.64] | 27.11% [2.45, 44.87] |

Each percentage is relative to its row's comparator. Brackets give 95% reader-bootstrap intervals. All 499 draws were estimable.

Current-word sensitivities predicted the change between the endpoints. Measuring both coordinates on the calibration text improved the prediction of middle-position curvature beyond either specified immediate-only model. This comparison concerns the outcome predicted by adding both measurements. It does not identify the unique contribution of the curvature input, which would require a different comparator. The absolute predictions obtained directly from the flexible word model before fitting the other-reader mapping increased joint error by 64.35% relative to the training-reader mean. The fitted mapping is important to the strength of the rival.

Immediate processing outside these specifications, unmeasured features, and noise in estimated reader sensitivities could also produce an incremental predictive advantage. The findings therefore limit the predictive sufficiency of two specified current-word models. They do not establish delayed semantic processing. The intervals quantify reader sampling uncertainty conditional on the observed materials and folds; the many reused partitions do not constitute independent replications.

## Verification

The program checks the original RT input hash and reproduces all released exact-offset target profiles and the count of pairs at each lag. Direct indexed word-level prediction checks the generated profiles for three readers and two partitions in both directions. Direct held-out least squares independently reproduces all six models' losses in three partitions under unweighted and bootstrapped fits. An independent reconstruction from the original word and reading-time records also verified all 3,456 observed coordinates, all 3,456 flexible generated coordinates and all 3,456 linear generated coordinates to an absolute discrepancy below 1e−14.
