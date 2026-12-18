# ERP Rectification and SPR Clipping Sensitivities

This package contains two prospectively specified secondary sensitivity modules for the relational-observability empirical analysis.

1. `01_Unrectified_ERP_Sensitivity.ipynb` removes only zero rectification from the frozen ERP and Phase III design.
2. `02_SPR_Clipping_and_Signed_Slope_Sensitivity.ipynb` preserves every pre-clipping SPR slope, audits clipping, and runs signed-safe and no-clipping families.

Read the [frozen protocol](config/SECONDARY_SENSITIVITIES_FROZEN_PROTOCOL.md) for the declared analysis rules. The [executed ERP sensitivity](notebooks/executed/01_Unrectified_ERP_Sensitivity_executed.ipynb) and [executed SPR sensitivity](notebooks/executed/02_SPR_Clipping_and_Signed_Slope_Sensitivity_executed.ipynb) contain the saved results.

## Audit Denominators and Interpretation

The SPR profile-level clipping summary uses only profiles with all three lag slopes valid (`n_valid == 3`). It reports 48,218 fully valid profiles and 166 invalid profiles separately; all invalid profiles are associated with P001. All-missing profiles are not counted as zero-clipping profiles.

The signed-safe temporal-allocation family and the clipped concentration family use distinct operator sets. Their effect sizes describe different measurement surfaces rather than a one-factor clipping contrast. The no-clipping subset is a selected-profile diagnostic with common-reader strata of 33 and 31.

Observer-separated ERP recovery was robust to removing zero rectification. The sensitivity does not establish exact equivalence between rectified and unrectified surfaces, but it shows that rectification is not necessary for either native-resolution recovery or three-bin survival.

## Provenance Records

The scientific protocol, operator registries, seeds, and interpretation rules were frozen before execution and remain in `config/` and the source notebooks. Source and executed notebooks are paired directly, while the integrated verifier checks required exports, schemas, row counts, and reported values. Git tags and the archived release identify the public version.

Raw public datasets are not included. Set `ODER_ERP_DATA_ROOT` and `ODER_SPR_DATA_ROOT` to local ERP CORE and Natural Stories data locations before rerunning.

Within the integrated empirical release, these modules run after notebooks `00A` through `04`. The ERP module reads the frozen Phase III protocol from `config/` and the locked rectified outputs from `outputs/phase3/`. The SPR module reads the locked clipped-family summary from `outputs/spr/`. Those inherited artifacts remain in their primary release locations and are not duplicated inside this directory. The loaders also retain compatibility with the earlier standalone repository layout. `run_release.py` supplies the integrated paths automatically; set `ODER_SECONDARY_SENSITIVITY_ROOT` and `ODER_PRIMARY_RELEASE_ROOT` only when running the modules outside that runner.

## Which draws contribute to the clipping-inactive interval?

The clipping-inactive comparison gave *r* = .206 with a 95% reader interval of [.044, .363]. The two strata share some readers and together contain 40 distinct readers. Each of 2,000 Poisson draws assigns one multiplicity to each reader. A stratum contributes only if those multiplicities sum to at least 30 within it. Individual correlations must also be finite.

Across the draws, 1,082 supplied all 1,250 estimates, 503 supplied some and 415 supplied none. The interval uses the 1,585 nonempty draws. The median in each draw summarizes the available estimates on the Fisher scale.

[Reader strata](outputs/spr/spr_no_clipping_subset_reader_strata.csv) · [Bootstrap estimates](outputs/spr/spr_no_clipping_subset_shared_bootstrap.csv)
