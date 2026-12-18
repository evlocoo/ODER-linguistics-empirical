# Designing the single-probe role-binding experiment

The design uses 160 simulated readers, 80 items, and 20 trials per reader at each probe time, for 6,400 trials in each simulated experiment. Under the loss model, 97.8% of two-sided 95% intervals excluded the specified acquisition-only prediction in the loss direction, while 25.7% excluded zero in the decline direction. A separate forced-choice rule selected the nearer of the two specified contrasts and chose the generating model in 97.6% of loss simulations and 97.4% of acquisition-only simulations.

Differential response completion could erase the smaller effect even with many more participants.

[Notebook 09](../../../executed/09_Reading_Profiles_and_Role_Binding_executed.ipynb) also derives the reporting threshold for choice accuracy. Its analytical deadline comparison uses delayed minus immediate success. The simulation here reports the opposite sign and calibrates the baseline on joint success.

## Experiment and estimand

Readers receive the same brief sentence redisplay. At the first possible signal or after a masked delay, separate trials ask once for the agent–patient relation. The primary outcome is a correct response before the common response window closes. Define D as early minus delayed success. The construction gives a shared delayed success probability of .7036. Early success is .7225 under turnover and .6662305243 under continuing acquisition without loss. Thus the quantitative accounts differ by 5.627 percentage points, whereas each account's within-history change is smaller. No participant data entered the simulations.

Each simulated reader sees each assigned item only once; every reader and every item contributes equally to both probe times. The experiment would randomly assign readers and items to counterbalanced slots, interleave trials, conceal each trial's probe time, and distribute sentence versions and response sides across the slots. The simulation fixes one independently randomized, balanced deadline layout per design and redraws reader and item effects and trial noise in every replication. It does not simulate sentence-version effects, sequence-dependent anticipation, practice, fatigue or dropout.

At baseline, 94% of responses finish on time at either probe. Conditional choice accuracies are the witness probabilities divided by .94. Bounded reader and item intercepts have standard deviations .04 and .025 on the choice-probability scale. Early-minus-late reader and item deviations have standard deviations .08 and .06 in the moderate case. Each source is independently sampled from a symmetric two-point distribution. A reader or item carries the same effects across all its trials. These assumed distributions define sensitivity scenarios. Their values and the two witness curves are unvalidated in humans. No clipping was needed.

## Operating characteristics

The table gives the probability that the two-sided 95% interval excludes zero in the direction predicted by the generating account, under stable 94% completion and moderate variation. Widths are mean half-widths in percentage points under turnover. Each result uses 1,200 simulated experiments. The maximum Monte Carlo standard error for a reported percentage is 1.45 percentage points. The complete results give Wilson 95% Monte Carlo intervals for each decision frequency.

| Readers | Items | Trials per reader per probe time | Total trials | Detect 1.89-point decline | Detect 3.74-point rise | 95% half-width |
|---:|---:|---:|---:|---:|---:|---:|
| 40 | 40 | 10 | 800 | 8.2% | 17.1% | 7.00 |
| 80 | 40 | 10 | 1,600 | 11.7% | 28.4% | 5.12 |
| 80 | 80 | 10 | 1,600 | 11.6% | 29.0% | 4.91 |
| 80 | 80 | 20 | 3,200 | 16.3% | 48.2% | 3.77 |
| 160 | 80 | 20 | 6,400 | 25.7% | 72.7% | 2.81 |
| 160 | 80 | 40 | 12,800 | 34.4% | 86.8% | 2.33 |
| 320 | 160 | 40 | 25,600 | 60.7% | 99.2% | 1.64 |
| 640 | 320 | 40 | 51,200 | 90.0% | 100.0% | 1.15 |

At 160/80/20, Monte Carlo intervals for directional power are 23.3–28.2% for the decline and 70.1–75.1% for the rise. Forced selection of the nearer numerical contrast has intervals 96.6–98.3% and 96.4–98.2%, respectively. Under the turnover generator, 97.8% of intervals exclude the specified acquisition-only contrast in the correct direction; the corresponding result under acquisition-only is 97.2%. Excluding one stipulated contrast leaves other mechanisms available. The forced rule would select turnover even with precisely zero change because zero lies closer to +1.89 than to −3.74. If the absolute outcome levels were exactly known, an early-only likelihood comparison could also discriminate the two numerical examples. The simulated contrast uses both arms and permits an unknown common additive offset.

At 640/320/40, the decline detection rate of 90.0% has a Monte Carlo interval of 88.2–91.6%. It falls to 50.0% (47.2–52.8%) when the reader and item slope deviations double, and rises to 98.6% when they halve. All 1,200 simulations detected the larger rise under moderate heterogeneity (99.7–100% Monte Carlo interval). Reducing completion in both arms to 88% attenuates the decline to 1.77 points and gives 86.4% detection at this size. Eighty critical trials per reader precede any allowance for fillers or practice, so feasibility is a substantive dependency.

## Compliance and inference

Holding the underlying choice probabilities and late completion fixed, moving early completion from .94 to .915 shifts the turnover contrast from +1.89 to −0.0315 percentage points. Moving it instead to .965 raises the observed contrast to +3.8115 points. With equal underlying early and late choice accuracy, the two compliance shifts alone generate observed contrasts of −1.8713 and +1.8713 points. At 640/320/40, the design detects the corresponding negative or positive observed effect in 89.6% (87.7–91.2%) and 88.8% (86.8–90.4%) of simulations. These effects are real on the correct-on-time scale and ambiguous about changes in role knowledge. More trials do not resolve that ambiguity. Pooled proportions can conceal response drift specific to a given item, participant or latent state.

Each interval uses reader and item cluster sums, subtracts their shared reader–item contribution and applies a finite-cluster adjustment and a t critical value. Across 54 simulation cells, all 64,800 intervals were defined. Under the eight primary observable nulls, two-sided rejection ranged from 4.0% (3.0–5.3% Monte Carlo interval) to 6.25% (5.02–7.76%, the 40-reader/40-item design). Coverage of the true behavioral contrast across all scenarios ranged from 93.1% to 96.6%. The lowest coverage occurred with high timing-effect variation at 640/320/40 under turnover (91.5–94.4% Monte Carlo interval). These diagnostics justify treating the nominal level as approximate. An independent calculation of the exact sampling variance for the specified balanced generator gave empirical SD/exact SD ratios of .966–1.039 and mean cluster SE/exact SD ratios of .986–1.001.

## Decision before recruitment

Pilot the fixed-duration redisplay and response window, through both possible signals, in the intended reader and item populations. Estimate on-time completion, role reversals, and lateness by arm, trial position and sentence structure. Retain an unscored late-response interval with no second prompt, and check whether readers still observe the scored deadline. Later choices cannot establish what was available when the original signal occurred. Measure reader- and item-level variation in timing effects with uncertainty, assess ceiling/floor rates, and rerun the design calculation over the supported ranges. Predeclare the smallest consequential change in correct-on-time reporting and its required interval precision. The 160/80/20 design could be informative about two sharply stipulated alternatives, but is a poor test of the 1.89-point decline. The 640/320/40 example meets 80% power for that decline under moderate variation and falls short under high variation. The empirical pilot must determine which design is supportable before confirmatory recruitment.

## Reproduction

From this directory, use the revision environment and a fresh working copy, as the [integrated runner](../reproduce_all.py) does. Choose an unused destination each time. Both programs write beside their scripts, so running them here would overwrite the reference files.

```bash
python -c "import shutil; shutil.copytree('.', '../role-work')"
python ../role-work/simulate.py
python ../role-work/validate.py
```

Compare the three generated files in `../role-work/` with the references here. The integrated workflow performs the numerical comparison automatically.

The frozen assumptions are in `plan.md`. The script writes `operating_characteristics.csv` and `run_metadata.json`; the validation script writes `variance_check.csv`. The string `null` in the model column denotes equal underlying choice accuracy. In pandas use `read_csv(..., keep_default_na=False)` to retain the label. Blank model-selection fields apply to the null generator. The [original example](../inputs/role_witness/verify.py) supplies the two predicted contrasts.
