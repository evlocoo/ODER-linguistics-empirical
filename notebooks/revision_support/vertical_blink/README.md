# Vertical-blink sensitivity of the ERP CORE relatedness-waveform finding

The analysis pairs the peak timing of the scalp relatedness difference wave on one trial half with late relative to early activity on the other. On the original 40 participants and 4,800 trials, the cross-half association persisted after participant-specific subtraction of the scalp signal predicted by vertical eye activity. Both temporal resolutions retained a positive association. The intervals for the change in association remain wide. This exploratory sensitivity supplements the locked primary analysis.

| Resolution | Original symmetric correlation (95% interval) | After correction (95% interval) | Paired change in Fisher z (95% interval) |
|---|---:|---:|---:|
| Native | .393 [.207, .554] | .374 [.169, .543] | −.023 [−.207, .162] |
| Three bins | .396 [.156, .584] | .415 [.184, .601] | +.023 [−.120, .197] |

After correction, the native-minus-three-bin contrast was −.050 Fisher z [−.193, .106]. The symmetric correlation averages the Fisher-transformed A-timing/B-localization and B-timing/A-localization correlations and transforms back. The paired intervals use the original 2,000 whole-participant bootstrap draws; they condition on the recorded trials, locked split, and estimated correction. At native resolution, the two directional correlations changed from .442/.343 to .328/.417. At three-bin resolution, they changed from .354/.437 to .440/.390.

## Correction and checks

The analysis used 1024-Hz EEG in its native acquisition reference and the original 30 related and 30 unrelated targets per participant per half. It retained every participant and every scored trial. The four-channel scalp average used FCz, Cz, CPz, and Pz. Unrelated-minus-related difference waves were polarity-oriented, rectified and scored with the original native and three-bin operators. All 160 uncorrected participant/half/resolution score pairs reproduced their archived counterparts.

The correction estimated a separate scalp-to-eye transfer coefficient for each participant and scalp electrode from voltage steps in bipolar vertical EOG (FP2 minus VEOG_lower) outside all target epochs. See plan.md for the fixed detection and exclusion rules. The median participant had 135 eligible calibration events (range 11–332). Coefficients estimated on alternating events were evaluated on the complementary events. Measured as the median absolute ratio of the scalp voltage step to the eye voltage step, held-out transfer decreased in 40/40 participants at FCz, Cz, and CPz and 36/40 at Pz. The median within-participant reductions were 72.7%, 62.1%, 49.0%, and 17.2%, respectively. Mean 300–500-ms baseline-adjusted bipolar vertical EOG was 12.90 µV lower on unrelated than related targets under this polarity convention.

The result supports recurrence in the recorded scalp relatedness contrast under this targeted vertical-blink correction. The control addresses one propagation model. The frontal EOG derivation can also contain neural signal, and residual ocular activity or overlapping neural responses can influence peak position. These results do not establish equivalence of the pipelines, equivalence of the resolutions, or the latency of an isolated neural generator.

## Reproduction

With the revision dependencies installed, run this from the directory containing this guide:

```sh
python verify_statistics.py
```

This checks the reported intervals using the included participant scores and direct correlations for each participant-bootstrap draw. See [unrounded estimates and intervals](results/paired_results.json).

### Optional rebuild from raw EEG

The numerical environment used Python 3.12.16. The program accepts either the frozen EEG headers and voltage files, or the verified NEMAR mirror layout produced by download.py. The latter route downloads approximately 2.5 GB. The mirror rewrote the MATLAB header containers. Its 40 voltage files and all 40 event tables match the original release hashes byte for byte. run.py verifies each mirror-header digest, checks every event code and sample latency against the original-hash event table, validates channel order and units, verifies the original trial assignments, and reproduces each uncorrected score before reporting the paired result. Native original-header mode checks the original header and sample-file hashes. The mirror header was also compared with the original OSF header for 20 participants: all 33 channel labels and their order, recording dimensions, sample rates, and all 7,243 event labels and latencies agreed. For participants 001, 002, 025 and 034 a separate computation using the original headers subtracted each channel’s fitted vertical-EOG contribution directly before baseline correction and averaging. All 16 corrected peak latencies matched exactly; the largest difference among the 16 localization scores was below 1.6 × 10⁻¹³ µV.

```sh
python -m pip install -r requirements.txt
python test_blink.py
python download.py raw
python run.py raw --output rerun
```

results/blink_diagnostics.json contains the fitted coefficients, event sample indices and held-out diagnostics. results/uncorrected.csv and results/corrected.csv contain the paired participant scores. reference/ contains the original assignment registry, frozen file manifest, scores, bootstrap schedule and mirror-header digests.

## Input provenance and terms

- [Corrected scores](results/corrected.csv), [uncorrected scores](results/uncorrected.csv), and the [archived comparator scores](reference/archive_scores.csv) supply participant-level timing and localization measurements. [Blink diagnostics](results/blink_diagnostics.json) describe the fitted correction and held-out checks. [Paired results](results/paired_results.json) record the correlations and intervals.
- The [reference directory](reference/) includes the frozen trial assignments, original participant bootstrap schedule, original ERP input manifest, and NEMAR acquisition integrity table. These support the original analysis and recording checks. The companion includes no raw EEG or EEG headers. The standard run computes the statistics from the supplied scores. Rebuilding the scores requires acquiring the recordings using the instructions above.
- Credit Emily S. Kappenman, Jaclyn L. Farrens, Wendy Zhang, Andrew X. Stewart, and Steven J. Luck for ERP CORE. [ERP Info](https://erpinfo.org/erp-core) states CC BY-SA 4.0 for the [original ERP CORE resources](https://doi.org/10.18115/D5JW4R). The [versioned NEMAR dataset record](https://www.nemar.org/dataset/nm000132?v=v1.1.1) lists CC BY 4.0 for its mirror, ERP CORE dataset nm000132, version 1.1.1 ([dataset DOI](https://doi.org/10.82901/nemar.nm000132)). These labels apply to the respective source distributions. The frozen companion reference materials retain their [original notice](reference/LICENSE).

## Sources

- Kappenman and colleagues, ERP CORE N400 recordings and documentation. [ERP CORE](https://erpinfo.org/erp-core), [N400 OSF component](https://osf.io/29xpq/), [original BIDS release](https://doi.org/10.18112/openneuro.ds003068.v1.0.0).
- NEMAR ERP CORE data mirror, version 1.1.1. [Dataset](https://github.com/nemarDatasets/nm000132), [data distribution](https://data.nemar.org/nm000132/v1.1.1/).
- Cooper, empirical reproducibility release v1.0.0, commit 34d0b9fc7f51126e1bf92ed901fe55defb019234. [Frozen source and reference tables](https://github.com/evlocoo/ODER-linguistics-empirical/tree/34d0b9fc7f51126e1bf92ed901fe55defb019234). The original reference materials retain their source license, included here as reference/LICENSE.
- Zhang and colleagues, “Evaluating the effectiveness of artifact correction and rejection in event-related potential research.” This study documented condition-dependent blink activity in the same N400 recordings. Its published correction procedure differs from the native-grid sensitivity evaluated here. [Psychophysiology](https://doi.org/10.1111/psyp.14511).
