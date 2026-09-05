# Phase III ERP Resolution-Compression Protocol

**Protocol:** `ODER_ERP_RESOLUTION_COMPRESSION_V1`  
**Status:** primary contrasts frozen before outcome execution; operator-family eligibility audited before release
**Role:** disconfirmable test of operator-limited observability

## Scientific Question

Does deterministic compression of the `300-500 ms` semantic-negativity surface change recovery and identification of observer-indexed timing-localization structure? Attenuation, persistence, strengthening, nonmonotonicity, and null results carry equal reporting status.

## Inherited ERP Analysis

The analysis inherits the corrected Phase II direct EEGLAB loader, input manifest, 40 subjects, canonical `FCz/Cz/CPz/Pz` channel average, baseline, polarity transformation, trial-event rules, `300-500 ms` window, primary trial split, 200 repeated trial splits, bidirectional cross-fit, Fisher-z symmetric statistic, amplitude control, observer bootstrap, and shared subject-pairing permutation.

Trial halves remain separate. Each half is compressed independently before any timing or localization metric is extracted.

## Resolution Ladder

The frozen ladder is `native, 20, 10, 5, 3, 2` bins. Every finite reconstruction uses equal-duration bins anchored at exactly `300 ms` and `500 ms`. Samples are assigned left-closed/right-open, except that the final bin includes `500 ms`. Samples within each bin are replaced by the bin mean; samples outside the analysis window remain unchanged.

Canonical binned peak latency is the center of the maximum-mean bin. If several bins have exactly equal maximum means, their centers are averaged and the tie is recorded. Native ties use exact equality among maximum-valued native samples and are separately labeled sample-based.

The early/late boundary remains exactly `380 ms`. Piecewise-constant mass from a bin crossing that boundary is allocated to early and late intervals by exact overlap duration. Fractional area, proportions, means, and centroids are integrated analytically from the finite-bin representation.

## Primary Analysis

At each resolution, the canonical `peak_latency x late_minus_early_mean` relation reports:

- A-to-B and B-to-A Pearson correlations;
- Fisher-z symmetric Pearson correlation;
- direction-specific and symmetric amplitude-controlled Pearson correlations;
- direction-specific and symmetric Spearman correlations;
- a shared-observer-bootstrap interval;
- a shared subject-pairing permutation probability;
- the distribution across the unchanged 200 repeated trial splits.

The same bootstrap sample and the same subject permutation are used at every resolution within each iteration.

The primary contrast is `z(r_native) - z(r_K=3)`, tested one-sided in the frozen native-greater-than-three-bin direction. The secondary trend is the OLS slope of symmetric Fisher z against `log2(K)` for `K = 2, 3, 5, 10, 20`; the native point is excluded. Both estimates receive shared-bootstrap intervals and shared-permutation finite probabilities.

## Identifiability

Every resolution exports finite-subject counts, proportions, distinct values, exact peak ties, between-subject variance, non-load-bearing cross-half reliability, native-compressed metric correlations, direction-specific correlations, amplitude-controlled results, and exclusions.

## Declared Operator Family

All 16 previously declared timing/localization pairs are retained wherever mathematically defined. Ten formula-distinct pairs carry family-level summaries. Six proximity, identity, or cross-namespace-alias pairs remain descriptive. In particular, `localization_centroid` is formula-identical to the timing operator `temporal_centroid` and therefore cannot contribute a distinct localization coordinate to the eligible family. No replacement operator is introduced.

The frozen descriptive categories are:

- peak-location timing: `peak_latency`;
- cumulative/distributional timing: `fractional_area_latency_50`, `temporal_centroid`;
- smoothed-peak timing: `peak_latency_smoothed`;
- allocation contrast: `late_minus_early_mean`;
- peak-shape contrast: `late_minus_early_peak`;
- concentration/allocation proportion: `early_proportion`;
- temporal-location diagnostic: `localization_centroid` (descriptive cross-namespace alias).

Selective survival across these categories is descriptive only; no post-outcome family contrast will be added.

## Integrity

The run requires 5,000 shared subject permutations, 2,000 shared observer bootstraps, syntax validation, clean-kernel execution, frozen input-manifest verification, a machine-readable integrity report, no silent exclusions, no manuscript changes, and no outcome-based modification of bins, windows, operators, contrasts, or nulls.

`PASS` means computational integrity only.
