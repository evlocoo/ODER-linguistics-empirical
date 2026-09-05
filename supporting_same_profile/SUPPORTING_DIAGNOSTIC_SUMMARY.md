# Supporting Same-Profile Diagnostic Summary

## Corrected ERP findings

- The direct raw-data route reproduces the frozen canonical coupling: Pearson `r = 0.6171133`.
- The eligible same-profile ERP family contains 351 specifications on a common intersection of 39 subjects.
- Predicted-sign preservation is 100%; shared-permutation `p = 0.0914`.
- Median signed Pearson is `0.7742`; corrected `p = 0.0002`.
- Median signed Spearman is `0.7955`; corrected `p = 0.0002`.
- The corrected observer-pairing family row is `CHECK` because sign preservation and median effect summaries do not give the same inferential result.

## Corrected SPR findings

- The canonical two-position pair remains a descriptive visualization but is classified as algebraically coupled.
- The eligible same-profile family contains 10 three-position specifications on a common intersection of 174 readers.
- Predicted-sign preservation is 90%; shared-permutation `p = 0.1446`.
- Median signed Pearson is `0.1078`; corrected `p = 0.0332`.
- Median signed Spearman is `0.0835`; corrected `p = 0.0598`.
- Operator-family robustness and the corrected reader-pairing family row are `CHECK`.

## Implementation verification

Both datasets pass the required checks for shared mapping, identity recovery, fixed-seed reproducibility, changed-seed sensitivity, specification-row-order invariance, finite nonzero empirical probabilities, and one recorded mapping per iteration.

## Scope

These are supporting same-profile diagnostics. The observer-separated analyses and the temporal-compression experiment are reported in notebooks `01`, `02`, and `04` and their corresponding outputs.
