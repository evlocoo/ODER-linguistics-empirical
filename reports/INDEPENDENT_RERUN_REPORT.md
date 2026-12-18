# Independent ERP/SPR Rerun Report: Original Ten-Notebook Workflow

This historical report records the original release run, including its 159/159 integrity checks. For the current twelve-stage revision workflow, follow the [empirical companion quick start](../README.md#quick-start-reproduce-the-revision).

## Summary

An independent rerun of the full relational-observability empirical workflow was completed from the release candidate package. The workflow executed all ten notebooks against ERP CORE and Natural Stories, rebuilt the paper-facing figures, and passed the release verifier.

Final status: **PASS**

- Notebooks executed: **10/10 PASS**
- Release-integrity checks: **159/159 PASS**
- Claim-manifest rows resolved: **22/22**
- Paper-facing figures built: **11/11**
- Raw data copied into package: **No**

## Rerun Package

Rerun package:

```text
.
```

All notebook execution outputs, regenerated figures, and verifier reports were written inside the release candidate package.

## Runtime Inputs

ERP CORE data root:

```text
ODER_ERP_DATA_ROOT
```

Natural Stories data root:

```text
ODER_SPR_DATA_ROOT
```

Python environment:

```text
Python 3.11 environment defined by environment.yml
```

Dependency check passed before execution. The environment resolved `nbformat`, `nbclient`, and `pandas`, and the runner completed with the requested Python interpreter.

## Scientific Boundaries Observed

The rerun used the release-audited operator registries and eligibility rules. Timing and localization operators that are formula-identical across namespaces do not enter formula-distinct family summaries.

Preserved:

- operator definitions;
- canonical specifications;
- windows and lag definitions;
- predicted signs;
- exclusions and eligibility rules;
- permutation and bootstrap logic;
- null constructions;
- tolerances and expected values;
- manuscript text;

No raw ERP or SPR datasets were copied into the rerun package.

The recorded historical ERP strict-window detrend artifact was verified without regeneration.

P3-TIE1 remained classified as post-diagnostic and nonblocking.

Git and the archived release identify the released source; the verifier checks the frozen protocol, required outputs, and manuscript-facing claims.

## Execution Command

The full runner was executed from the isolated rerun package with runtime data paths supplied through environment variables:

```powershell
$env:ODER_ERP_DATA_ROOT='C:\path\to\ERP_CORE_N400'
$env:ODER_SPR_DATA_ROOT='C:\path\to\naturalstories-master.zip'
python run_release.py
```

The verifier was then run:

```powershell
python verify_release.py
```

## Notebook Execution Table

| Order | Notebook | Stage | Status | Seconds |
|---:|---|---|---:|---:|
| 1 | `notebooks/source/00A_ERP_Surface_and_Operator_Verification.ipynb` | primary | PASS | 4.4 |
| 2 | `notebooks/source/00B_SPR_Surface_and_Operator_Verification.ipynb` | primary | PASS | 3.1 |
| 3 | `notebooks/source/01_ERP_Observer_Separated_Recovery.ipynb` | primary | PASS | 102.7 |
| 4 | `notebooks/source/02_SPR_Observer_Separated_Recovery.ipynb` | primary | PASS | 539.5 |
| 5 | `supporting_same_profile/notebooks/source/ODER_ERP_N400_verification_corrected_v2.ipynb` | supporting | PASS | 53.9 |
| 6 | `supporting_same_profile/notebooks/source/ODER_SPR_Natural_Stories_verification_corrected_v2.ipynb` | supporting | PASS | 14.4 |
| 7 | `notebooks/source/03_Cross_Surface_Relational_Synthesis.ipynb` | primary | PASS | 3.0 |
| 8 | `notebooks/source/04_ERP_Temporal_Compression.ipynb` | phase3 | PASS | 155.0 |
| 9 | `secondary_sensitivities/notebooks/source/01_Unrectified_ERP_Sensitivity.ipynb` | secondary | PASS | 147.6 |
| 10 | `secondary_sensitivities/notebooks/source/02_SPR_Clipping_and_Signed_Slope_Sensitivity.ipynb` | secondary | PASS | 173.2 |

Total runtime was approximately **19.9 minutes**.

The execution report is stored at:

```text
reports/notebook_execution_report.csv
```

## Release Verifier Totals

The release verifier completed successfully.

| Verifier category | Result |
|---|---:|
| Integrity checks | 159/159 PASS |
| Hard failures | 0 |
| Unresolved post-diagnostic artifacts | 0 |
| Claim-manifest rows | 22 |
| Claim rows resolved | 22/22 |
| Paper-facing figures | 11/11 built |
| Warnings | None |

Generated verifier reports:

```text
reports/release_integrity_report.csv
reports/RELEASE_VALIDATION_REPORT.md
reports/paper_figure_generation_report.csv
```

## Release Synchronization

- `release_integrity_report.csv`: **159/159 PASS**
- `claim_to_artifact_manifest.csv`: **22 rows resolved**
- claim outputs: **all present**
- claim statuses: **all PASS**

## Manuscript-Facing Values Verified

### Primary ERP

| Check | Rerun value | Expected value | Status |
|---|---:|---:|---:|
| Primary symmetric Pearson `r` | 0.3933467906809612 | 0.3933467906809612 | PASS |
| Bootstrap CI low | 0.2067830379801072 | 0.20678303798010722 | PASS |
| Bootstrap CI high | 0.5542657924881933 | 0.5542657924881933 | PASS |
| Corrected empirical `p` | 0.0003999200159968 | 0.0003999200159968006 | PASS |
| Partial amplitude `r` | 0.4313055502021473 | 0.4313055502021473 | PASS |
| Spearman rho | 0.4132785823109967 | 0.4132785823109967 | PASS |
| Repeated split median `r` | 0.3049875105692561 | 0.3049875105692561 | PASS |

### Primary SPR

| Check | Rerun value | Expected value | Status |
|---|---:|---:|---:|
| Total partitions | 126 | 126 | PASS |
| Scored partitions | 125 | 125 | PASS |
| Minimum stratum reader `n` | 96 | 96 | PASS |
| Partition-specification estimates | 1250 | 1250 | PASS |
| Median symmetric signed `r` | 0.1031762619370084 | 0.10317626193700846 | PASS |
| Bootstrap CI low | -0.0263911672153455 | -0.02639116721534552 | PASS |
| Bootstrap CI high | 0.2968425447741455 | 0.29684254477414557 | PASS |
| Empirical `p` | 0.0161967606478704 | 0.016196760647870425 | PASS |
| Sign preservation percent | 88.88000000000001 | 88.88000000000001 | PASS |
| Sign preservation `p` | 0.0611877624475105 | 0.0611877624475105 | PASS |
| Unscored partition audit | P001:19 | P001:19 | PASS |

### Phase III ERP Resolution Compression

| Check | Rerun value | Expected value | Status |
|---|---:|---:|---:|
| Native symmetric Pearson `r` | 0.3933467906809612 | 0.3933467906809612 | PASS |
| 3-bin symmetric Pearson `r` | 0.3963410285171292 | 0.3963410285171292 | PASS |
| Native minus K3 Fisher `z` | -0.0035472675283227 | -0.0035472675283227395 | PASS |
| Contrast CI low | -0.1552593371486548 | -0.15525933714865486 | PASS |
| Contrast CI high | 0.1717321716687562 | 0.1717321716687562 | PASS |
| One-sided permutation `p` | 0.5100979804039192 | 0.5100979804039192 | PASS |
| Finite-resolution trend | -0.0104874312235701 | -0.010487431223570135 | PASS |
| Trend one-sided permutation `p` | 0.6430713857228554 | 0.6430713857228554 | PASS |
| Native distinct peak values | 34.5 | 34.5 | PASS |
| K3 distinct peak values | 3.0 | 3.0 | PASS |
| K3 location/native correlation | 0.9886704826732974 | 0.9886704826732974 | PASS |

### Supporting ERP Formula-Distinct Diagnostics

| Check | Rerun value | Status |
|---|---:|---:|
| Eligible Phase III pairs per resolution | 10 | PASS |
| Same-profile formula-distinct specifications | 1,400 | PASS |
| Same-profile median Pearson `r` | 0.6008246934066872 | PASS |
| Desynchronization, aligned median `r` | 0.6195471072867709 | PASS |
| Desynchronization, 250-ms median `r` | 0.005320999268851956 | PASS |
| Desynchronization sign preservation | 31.851851851851855% | PASS |
| Residual-null observed median signed `r` | 0.7600044134487259 | PASS |
| Residual-null median | 0.6613377960830154 | PASS |
| Residual-null probability | 0.004497751124437781 | PASS |
| Same-profile family sign-count probability | 0.09958008398320337 | CHECK |

The final row is retained as a mixed supporting diagnostic: the sign-count statistic is nondecisive, while the median signed Pearson and Spearman reassignment probabilities are both 0.0001999600079984003. It does not carry the primary observer-separated ERP claim.

### Secondary ERP Sensitivity

| Check | Rerun value | Expected value | Status |
|---|---:|---:|---:|
| Unrectified native symmetric Pearson `r` | 0.329569625130705 | 0.329569625130705 | PASS |
| Rectified native symmetric Pearson `r` | 0.3933467906809612 | 0.3933467906809612 | PASS |
| Integrity report | 12/12 | all PASS | PASS |

### Secondary SPR Sensitivity

| Check | Rerun value | Expected value | Status |
|---|---:|---:|---:|
| Fully valid profiles | 48218 | 48218 | PASS |
| Invalid profiles | 166 | 166 | PASS |
| Zero-clipped fraction | 0.856111825459372 | 0.856111825459372 | PASS |
| One-clipped fraction | 0.1285826869633747 | 0.1285826869633747 | PASS |
| Two-clipped fraction | 0.0153054875772533 | 0.015305487577253307 | PASS |
| Three-clipped fraction | 0.0 | 0.0 | PASS |
| All-negative fraction | 0.0 | 0.0 | PASS |
| Nonpositive clipped-total fraction | 0.0 | 0.0 | PASS |
| Invalid partition audit | 166:P001 | 166:P001 | PASS |

### Signed SPR and No-Clipping SPR Modules

| Check | Rerun value | Expected value | Status |
|---|---:|---:|---:|
| Signed-safe median signed `r` | 0.4914918117492471 | 0.4914918117492471 | PASS |
| Signed-safe CI low | 0.4073346570690929 | 0.40733465706909294 | PASS |
| Signed-safe CI high | 0.5768124059899034 | 0.5768124059899034 | PASS |
| Signed-safe pairing probability | 0.0001999600079984 | 0.0001999600079984003 | PASS |
| Signed-safe sign preservation | 100.0 | 100.0 | PASS |
| Signed-safe sign probability | 0.0227954409118176 | 0.022795440911817635 | PASS |
| No-clipping median signed `r` | 0.205672277706691 | 0.205672277706691 | PASS |
| No-clipping CI low | 0.0443545800804834 | 0.04435458008048344 | PASS |
| No-clipping CI high | 0.3626805501668292 | 0.3626805501668292 | PASS |
| No-clipping pairing probability | 0.0001999600079984 | 0.0001999600079984003 | PASS |
| No-clipping stratum minimum | 31 | 31 | PASS |
| No-clipping stratum maximum | 33 | 33 | PASS |
| Signed-safe detail export | 750 rows, required columns present | 750 rows, required columns | PASS |
| Signed-safe permutations | 5000 | 5000 | PASS |
| Signed-safe bootstraps | 2000 | 2000 | PASS |
| No-clipping detail export | 1250 rows, required columns present | 1250 rows, required columns | PASS |
| No-clipping permutations | 5000 | 5000 | PASS |
| No-clipping bootstraps | 2000 | 2000 | PASS |

## Claim Manifest

The manifest contains **22 manuscript-facing claim rows**. All rows resolved with source notebook present, output artifacts present, and integrity status PASS.

Claim groups represented:

- ERP provenance;
- primary ERP crossfit result;
- ERP repeated-split robustness;
- ERP amplitude control;
- ERP geometry diagnostics;
- ERP pooling diagnostic;
- ERP desynchronization diagnostic;
- ERP temporal-gradient control;
- primary SPR family result;
- SPR coverage audit;
- SPR heterogeneity diagnostics;
- SPR geometry diagnostics;
- SPR pooling diagnostic;
- SPR desynchronization diagnostic;
- Phase III compression contrast;
- Phase III resolution ladder;
- Phase III post-diagnostic tie analysis;
- secondary ERP unrectified sensitivity;
- secondary ERP rectified comparison;
- secondary SPR clipping sensitivity;
- secondary SPR signed-safe sensitivity;
- secondary SPR no-clipping selected-profile diagnostic.

Manifest file:

```text
manifests/claim_to_artifact_manifest.csv
```

## Paper-Facing Figures

The figure builder completed successfully and built the expected eleven paper-facing figures.

Generated paper figures:

```text
paper_figures/primary/erp_crossfit_stability.png
paper_figures/primary/erp_pooling.png
paper_figures/primary/erp_desynchronization.png
paper_figures/primary/spr_clipped_family.png
paper_figures/secondary/spr_signed_allocation_and_surface_comparison.png
paper_figures/secondary/erp_native_vs_three_bin_focal.png
paper_figures/primary/erp_identifiability.png
paper_figures/primary/erp_rectified_resolution_ladder.png
paper_figures/secondary/erp_unrectified_resolution_ladder.png
paper_figures/appendix_phase3_operator_heatmap.png
paper_figures/figure_5_spr_geometry_null.png
```

The generated figure-source map is present:

```text
paper_figures/figure_source_map.csv
```

## Runtime Warnings

The run emitted Windows/Jupyter runtime warnings:

- `RuntimeWarning` from `zmq` about the Windows Proactor event loop and selector-thread fallback;
- repeated IPython warnings that permissions could not be set in the local profile security directory;
- repeated IPython warnings that permissions could not be set on the local profile PID file.

These were runtime-environment warnings only. They did not stop notebook execution, did not produce notebook errors, and did not cause verifier failures.

## Release Identity

Git and the archived release identify the released source; the verifier checks the frozen protocol, required outputs, and manuscript-facing claims.

## Conclusion

The independent rerun passes the current release verifier. It preserves the primary manuscript-facing ERP, SPR, and compression values, resolves all 22 claim rows, and rebuilds the complete paper-facing figure set from the release-audited operator definitions.

This supports the empirical package as a reproducible release candidate.
