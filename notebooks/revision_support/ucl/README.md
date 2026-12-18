# Independent UCL transfer test of the three-position reading profile

21 November 2026. Secondary analysis of previously collected self-paced reading times.

## Three UCL questions

**Notebook 06 asks whether the two-coordinate result recurs when both competing models are fitted in UCL.** Both models were fitted on UCL training readers. For each held-out UCL reader, measurements from one set of sentences predicted the profile on a disjoint set. The two-coordinate model reduced held-out squared error by **18.32%** compared with the best fitted one-dimensional model. See [Notebook 06](../../executed/06_UCL_Reading_Profile_Transfer_executed.ipynb).

**Notebook 07 separately asks whether a rule fitted on Natural Stories transfers to UCL.** That comparison applies the Natural Stories rule to UCL readers. See [Notebook 07](../../executed/07_Reading_Profile_and_ERP_Comparisons_executed.ipynb).

**[Notebook 11](../../executed/11_Middle_Position_and_Matched_Windows_executed.ipynb) asks what the middle measurement adds when both endpoints and pace are available.** This exploratory comparison uses the same reader folds and sentence partitions. The resulting 14.93% gain has a different denominator from the prespecified 18.32% gain.

## Results

The primary row uses log reading times from the 54 eligible native English readers and counts lags over retained words.

The table reports the median relative reduction in held-out squared error when a linear mapping can use both timing coordinates to predict both coordinates on other sentences. Positive values favor the two-dimensional model. Every prediction is for a reader omitted from model fitting. Repeated predictions and sentence partitions overlap. They do not increase the number of independent readers.

| Specification | Readers | Full vs best linear one-dimensional model | Full vs single-bend model | Full vs endpoint alone | Endpoint / middle split-half correlations |
|---|---:|---:|---:|---:|---:|
| primary native retained log | 54 | 18.32% [8.90%, 33.67%] | 19.93% [13.42%, 37.03%] | 19.56% [6.52%, 30.58%] | 0.729 / 0.609 |
| primary native retained raw | 54 | 12.24% | 11.92% | 11.94% | 0.660 / 0.541 |
| primary native exact log | 54 | 17.42% | 19.22% | 19.79% | 0.724 / 0.607 |
| primary native adjusted log | 54 | 2.90% | 9.04% | 1.78% | 0.391 / 0.306 |
| all languages retained log | 89 | 25.85% | 26.09% | 28.89% | 0.767 / 0.653 |

Intervals are the 2.5th and 97.5th percentiles of 499 reader resamples. Each refits every model and all training-fold standardizations. Intervals condition on these sentences and folds. The natural comparison is a newly fitted predictive procedure, and model comparison does not count cognitive processes. The original published UCL supplement contains both self-paced and eye-tracking records. This study uses only the former. The timing outcome is unrelated to the response time for answering a quiz.

## Reproduction

Use Python 3.12 with NumPy 2.3.5 and pandas 2.2.3. Run these commands from the directory containing this guide. The supplied fixed stimulus scores make model inference optional.

```sh
python fetch_source.py
python verify_models.py
python verify_profiles.py
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python run.py inputs reproduced
OPENBLAS_NUM_THREADS=1 python diagnostic_intervals.py inputs reproduced
```

Compare `reproduced/results.json` with `output/results.json`. The saved sentence partitions allow independent checking. To use a previously downloaded publisher ZIP, run `python fetch_source.py --archive PATH_TO_PUBLISHER_ZIP`. The setup script verifies the archive checksum, then reconstructs the displayed words and the word-bearing predictor table locally. Source and predictor checksums and model revisions are in inputs/predictor_provenance.json. The publisher archive URL is the `SOURCE` constant in [fetch_source.py](fetch_source.py). Only after setup will you find the publisher tables, their README, `inputs/displayed_words.tsv` and `inputs/predictors.tsv` here. Optional regeneration of stimulus scores uses the scripts in scoring/, the model and tokenizer URLs in that JSON, and the listed Python packages. Original human response rows are available from the authors' supplement.

## Numerical and inferential checks

Profile calculations were compared against a direct regression implementation on synthetic inputs, including an omitted internal word. The full, reduced-rank, fixed-coordinate and single-bend prediction code was tested separately. The main run also requires complete agreement between two implementations for every linear-comparator bootstrap draw. An additional synthetic calibration in rank_ci_calibration.py used 100 generated panels for each of two conditions. Reader percentile intervals covered the exact fresh-reader gain of the particular fitted models in 90/100 rank-one and 97/100 rank-two panels under these two Gaussian designs. The intervals are approximate. They do not establish the dimensionality of a population.

Protocol SHA-256: 15c66cf7d110b8f9d82ffc2994504a4b46b2034c331ba98f291867b83e910dbb.

## Interpreting the prediction targets

The prespecified UCL procedure predicted the timing profiles of held-out readers across different sentence sets. The full model reduced squared error by 18.3% against the optimized one-dimensional linear model (95% reader interval 8.9% to 33.7%), 19.9% against a one-bend scalar model (13.4% to 37.0%), and 19.6% against the early–late coordinate alone (6.5% to 30.6%). Both halves of a held-out reader were excluded from fitting. The primary analysis retained 166,594 word times from 54 participants. The full results above include the unadjusted and adjusted estimators, raw/log timing, and broader reader cohort.

Exact displayed positions gave 17.4% improvement over rank one. Adjusting that estimator for word length, frequency in the stimulus corpus, serial position and sentence endings reduced the point estimate to 2.9%. After observing the results, we added reader-bootstrap intervals for the linear comparisons in every planned sensitivity, using the same fixed folds and 499 reader draws. The exact-position interval was 8.8% to 33.0% and the adjusted interval was −3.8% to 9.8%. This comparison cannot attribute the attenuation to a particular variable. The adjusted model changes the estimand and can reduce signal reliability. The gain uniquely attributable to surprisal beyond these covariates remains unresolved.

This research measures the organization of timing. Determining which semantic interpretation a reader could use requires a separate outcome. These data do not distinguish whether differences across the two corpora arose from sentence presentation, predictor, participants or other acquisition differences.

Source study: https://doi.org/10.3758/s13428-012-0313-y
Original experimental context: https://aclanthology.org/E12-1041/
Empirical preprint: https://www.preprints.org/manuscript/202609.0582
