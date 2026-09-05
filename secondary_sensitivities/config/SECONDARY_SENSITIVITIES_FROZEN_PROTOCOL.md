# Frozen Secondary Sensitivity Protocol

Protocol ID: `ODER_RECTIFICATION_CLIPPING_SENSITIVITY_V1`

Scientific status: prospectively specified secondary sensitivity, frozen before execution.

The primary ERP, SPR, and Phase III analyses remain unchanged. These modules test dependence on two declared measurement transformations: zero rectification of the ERP semantic-negativity surface and clipping of negative SPR surprisal-linked slopes.

## Module 1: Unrectified ERP

The comparison surface remains `max(-(U-E), 0)`. The sensitivity surface is `-(U-E)`. Only zero rectification is removed; polarity reversal is retained.

Hold fixed: 40 participants, raw-file hashes, event eligibility, FCz/Cz/CPz/Pz, -200 to 0 ms baseline, 300 to 500 ms analysis window, 380 ms boundary, primary split seed `2026071221`, 200 repeated splits beginning at seed `2026071230`, both cross-fit directions, 2,000 observer bootstraps with seed `2026071222`, 5,000 observer-pairing permutations with seed `2026071223`, finite probability `(b+1)/(B+1)`, native tie rules, compressed tie rules, and resolutions native/20/10/5/3/2.

Canonical estimators: first native-sample maximum; late mean minus early mean; analysis-window mean amplitude. The primary reported sensitivity statistic is the Fisher-z symmetric Pearson correlation. Pearson, Spearman, amplitude-controlled estimates, repeated splits, compression contrasts, cardinality, ties, exclusions, and native/compressed correspondence are all exported.

Signed-safe family eligibility is frozen in `erp_signed_safe_operator_registry.csv`. Operators requiring nonnegative mass are excluded without replacement.

Rectified-minus-unrectified differences use paired two-sided percentile bootstrap intervals. No directional rectification effect is predicted.

## Module 2: SPR Clipping and Signed Slopes

For each reader, partition, side, story set, lag 0/1/2, and raw/log transform, preserve the raw slope, covariance numerator, surprisal variance, finite aligned count, clipped slope, clipping indicator, and invalid reason.

The original clipped family remains unchanged. The signed-safe family uses signed peak lag, signed lag trend, signed late-minus-early allocation, and signed endpoint contrast. The algebraic audit excludes signed lag trend x signed endpoint contrast because, on lags 0/1/2, trend equals endpoint contrast divided by two. No signed ratio or concentration operator is used.

The signed family uses all 126 registered partitions, both directions, the original 96-reader starting universe, a 30-reader minimum, 5,000 shared reader-key permutations with inherited seed `2026071261`, 2,000 shared reader bootstraps with inherited seed `2026071262`, and finite probability `(b+1)/(B+1)`. Finite reader intersections are frozen from eligibility before outcomes are calculated.

The no-clipping subset applies the five original eligible pairs and two transforms only to profiles whose three raw slopes are nonnegative. It is a selected-profile diagnostic. Partitions below 30 common readers are unscored.

## Interpretation Rules

All outcomes are retained. ERP persistence supports robustness to rectification; attenuation identifies dependence on the nonnegative semantic-magnitude surface; a changed compression contrast identifies an effect on resolution survival. Similar signed and clipped SPR results reduce concern that clipping carries reader pairing. Signed location recurrence with weaker clipped concentration supports selective temporal-placement preservation. Strong attenuation indicates material transformation dependence. No-clipping success with reduced precision supports recurrence where clipping is inactive; insufficient coverage is a coverage result.

These modules do not rescue, correct, replace, or prospectively confirm the primary analyses. The manuscript is not modified.
