# Supporting Same-Profile ERP and SPR Diagnostics

This module preserves the corrected ERP and self-paced reading analyses produced under `ODER_RETRIEVAL_GEOMETRY_EXTENSION_V1`. Within the relational-observability release, these notebooks carry supporting same-profile diagnostics, including pooling, desynchronization, and the ERP temporal-gradient control. They do not replace the observer-separated primary analyses.

The correction applies one shared observer relabeling across every specification in a family, aligns family specifications to a documented common observer intersection, uses finite-permutation probabilities `(b + 1) / (B + 1)`, and audits formula-level operator dependence.

In historical outputs, `independent_pair` identifies formula-distinct pairs after exact-identity and proximity exclusions. Because both coordinates are extracted from the same observer profile, the label does not denote statistically independent data or observer-separated evidence.

The `corrected_v2` suffix identifies the same-profile protocol revision implementing common-observer alignment, shared family relabeling, finite permutation probabilities, and explicit dependence classification.

## Contents

- `notebooks/source/`: clean corrected source notebooks.
- `notebooks/executed/`: executed notebooks used to generate the included outputs.
- `outputs/erp/`: corrected ERP outputs, manifests, and reports.
- `outputs/spr/`: corrected SPR outputs, manifests, and reports.
- `outputs/shared_permutation_integrity_report.csv`: combined implementation checks.
- `config/retrieval_geometry_extension_v1.json`: frozen seeds and extension settings.
- `SUPPORTING_DIAGNOSTIC_SUMMARY.md`: concise summary of the supporting findings.
- `outputs/erp/erp_window_sensitivity.csv`: recorded historical strict-window temporal-gradient control.

`PASS` indicates that the declared computational criterion was satisfied. Mixed corrected family results are marked `CHECK` for scientific review.
