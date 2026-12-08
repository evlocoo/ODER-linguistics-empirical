# How calibration depth changes UCL reader-profile forecasts

With 12 calibration sentences, the two-coordinate model reduced held-out prediction error by **3.21%** relative to the best fitted one-dimensional model. With 48 sentences, the reduction was **12.02%**. Both models received the same calibration data at each depth and predicted the same reader’s profile on a full, disjoint sentence set.

This exploratory comparison varies how much reading data are available to measure displacement and curvature before predicting those coordinates in a held-out reader.

## Reproduction

Run with Python 3, NumPy, and pandas. The [repository setup](../../../../README.md#quick-start-reproduce-the-revision) builds the local UCL_Frequency_Sensitivity.zip with the three required inputs. A smaller ZIP containing these exact files also works. The program locates each by unique basename, checks its SHA-256 digest and checks the reconstructed 16-partition sentence assignment against the archived split table.

    python run.py --inputs /path/to/UCL_Frequency_Sensitivity.zip --output rerun.json

Compare the numeric contents of rerun.json with results.json. The script uses one BLAS thread and stores no reader-level record in its result. data.py reads selfpacedreading.RT.txt, selfpacedreading.subj.txt, and predictors.tsv. It builds the source profile using whole sentences sampled without replacement within reader, partition, direction, and schedule. The full target uses the other half. scoring.py fits and scores the models anew for each depth, direction, reader fold, schedule and bootstrap draw. protocol.md gives the seeds, length balancing, units, comparators, analysis status and contrasts fixed before examining these reduced-depth outcomes.

## Results

All 54 readers contributed to every depth. Each of the 16 partition estimates pooled errors over eight length-balanced calibration schedules, both directions, and the five repeated five-fold reader splits. The results below are medians of partition-wise gains. Intervals are marginal 95% percentile intervals from 499 paired reader-bootstrap draws that refit the models. They condition on these materials, folds and schedules.

| Observed calibration sentences | Median retained words / lag-two pairs | Less error than the best rank-one rule (95% interval) | Less error than predicting the training-reader mean (95% interval) | Excess full-model error over all available calibration (95% interval) |
|---|---|---|---|---|
| 12 | 167 / 143 | 3.21% (0.07, 4.60) | 7.75% (−4.38, 10.53) | 53.77% (30.01, 82.13) |
| 24 | 335 / 287 | 7.13% (1.9985, 11.47) | 16.47% (1.45, 23.71) | 37.29% (22.71, 57.59) |
| 36 | 502 / 430 | 9.84% (3.61, 17.03) | 23.32% (6.12, 32.25) | 26.37% (16.79, 40.38) |
| 48 | 670 / 574 | 12.02% (5.23, 21.61) | 27.75% (10.25, 37.75) | 18.67% (12.25, 28.70) |
| All available, median 105 (range 52–178) | 1,434 / 1,223 | 18.32% (8.90, 33.67) | 39.06% (20.77, 50.46) | Reference |

With 48 calibration sentences the two-coordinate advantage exceeded its value at 12 sentences by 8.81 percentage points (paired interval 4.56 to 17.72). At 12 sentences the gain over rank one had a lower interval limit near zero, and the interval for gain over the training-reader mean included zero. At 48 sentences the two-coordinate rule still had 18.67% more prediction error than when all calibration sentences were retained. The opposite-half evaluation measurements and fold-specific target scales stayed fixed in these comparisons.

The marginal lower limits at 36 and 48 sentences exceeded the earlier 2% relative-gain benchmark. At 24 sentences the lower limit was effectively on that benchmark (1.9985%). Precision from 499 bootstrap draws and the four tested depths does not support identifying a threshold between 24 and 36 sentences. The workload applies to length-balanced subsets of these readers' observed sentence records. Forecasting skill on a complementary aggregate profile does not establish the precision or reliability of any particular reader's score.

## Numerical checks

The reconstructed source table contained 166,594 retained word records. The shortest 12-sentence calibration had 119 valid lag-two pairs. No reader, layout, or bootstrap draw was dropped. The full-data analysis reproduced the archived point gain of 18.3195% and reader interval of 8.8965% to 33.6698%. Direct word-level covariance calculations verify the compact construction on one reduced profile. A separate ordinary least-squares implementation, with singular-value projection for rank-one regression, agreed with the weighted-moment error calculation for one evaluation layout at each depth under the original sample and a nonuniform bootstrap draw. Maximum absolute difference in summed squared error was below 4×10⁻¹³. The training-mean loss was invariant to calibration depth for every bootstrap draw and partition, as required by fixed targets.
