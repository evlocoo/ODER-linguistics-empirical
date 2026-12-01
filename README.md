# Relational Observability of Semantic Timing

This repository is the reproducibility package for the ERP and self-paced-reading analyses reported in **Relational Observability of Semantic Timing: What Pooling Erases and Temporal Compression Preserves**.

The paper asks a direct measurement question: when people differ in when a semantic response unfolds, do they also differ in where that response is distributed across time or word positions? The analyses estimate those two coordinates from separate observations and reunite them only through participant or reader identity. Measurement is separated; recovery occurs through correct observer pairing. This is the paper's observer-separated design.

The package contains the notebooks, exported results, figures, protocols, and claim map needed to inspect and reproduce the analyses on the ERP CORE N400 and Natural Stories measurement surfaces.

## Reading profiles and role-binding design

The [reading profiles and role-binding companion](notebooks/revision_support/reading_profiles_role_binding/README.md) includes two exploratory UCL analyses, a synthetic single-probe role-binding simulation, and independent verification. Its index links the plans, supplied inputs, scripts, and reference outputs. Start with [notebook 09](notebooks/source/09_Reading_Profiles_and_Role_Binding.ipynb), or run from the repository root using Python 3.12:

```sh
python -m venv .venv
# Activate .venv, then:
python -m pip install -r notebooks/revision_support/reading_profiles_role_binding/requirements.txt
python notebooks/revision_support/reading_profiles_role_binding/reproduce_all.py
```

Outputs go to `notebooks/revision_support/reading_profiles_role_binding/rerun/`; the supplied references stay unchanged. All inputs for these new analyses are included. Their environment is separate from the original ten-notebook release described below.

## Where to begin

- **To understand the analytical sequence:** begin with notebooks `00A` and `00B`, then follow notebooks `01` through `04`.
- **To inspect completed results without rerunning:** open the corresponding notebooks in `notebooks/executed/`, `supporting_same_profile/notebooks/executed/`, or `secondary_sensitivities/notebooks/executed/`.
- **To reproduce the analyses:** configure the two public datasets, create the environment, and run `python run_release.py` from the repository root.
- **To audit manuscript-facing claims:** open `manifests/claim_to_artifact_manifest.csv`, then run `python verify_release.py`.
- **To examine additional robustness analyses:** use the supporting same-profile and secondary-sensitivity directories after reading the primary sequence.

## Why the repository contains ten notebooks

The ten notebooks have three different roles. They should not be read as ten coequal analyses.

### Primary analytical sequence: six notebooks

These notebooks form the paper's principal analytical sequence.

| Order | Notebook | Purpose |
|---:|---|---|
| `00A` | [`00A_ERP_Surface_and_Operator_Verification.ipynb`](notebooks/source/00A_ERP_Surface_and_Operator_Verification.ipynb) | Verifies the ERP measurement surface, source records, and declared operators before relational estimation. |
| `00B` | [`00B_SPR_Surface_and_Operator_Verification.ipynb`](notebooks/source/00B_SPR_Surface_and_Operator_Verification.ipynb) | Rebuilds and audits the Natural Stories reading-time, token, and surprisal surface. |
| `01` | [`01_ERP_Observer_Separated_Recovery.ipynb`](notebooks/source/01_ERP_Observer_Separated_Recovery.ipynb) | Estimates ERP timing and localization from disjoint trial halves and tests recovery under correct participant pairing. |
| `02` | [`02_SPR_Observer_Separated_Recovery.ipynb`](notebooks/source/02_SPR_Observer_Separated_Recovery.ipynb) | Estimates reader timing and allocation across complementary story partitions and tests the shared reader-pairing null. |
| `03` | [`03_Cross_Surface_Relational_Synthesis.ipynb`](notebooks/source/03_Cross_Surface_Relational_Synthesis.ipynb) | Synthesizes the locked observer-separated results from notebooks `01` and `02` without combining their effect sizes. |
| `04` | [`04_ERP_Temporal_Compression.ipynb`](notebooks/source/04_ERP_Temporal_Compression.ipynb) | Tests whether ERP recovery changes when native timing is reduced to progressively coarser temporal representations. |

### Supporting same-profile diagnostics: two notebooks

These notebooks preserve the historical operator grids and the pooling, desynchronization, temporal-gradient, and related measurement-geometry diagnostics. Timing and localization are extracted from the same participant or reader profile. The results help characterize the measured surfaces but do not carry the paper's observer-separated recurrence claim.

- [ERP same-profile diagnostic](supporting_same_profile/notebooks/source/ODER_ERP_N400_verification_corrected_v2.ipynb)
- [SPR same-profile diagnostic](supporting_same_profile/notebooks/source/ODER_SPR_Natural_Stories_verification_corrected_v2.ipynb)

In historical same-profile outputs, `independent_pair` denotes formula-distinct operator pairs after exact-identity, proximity, and cross-namespace-alias exclusions. It does not denote statistically independent data or observer-separated estimation.

### Secondary sensitivities: two notebooks

These notebooks examine alternative measurement choices separately from the locked cross-surface synthesis.

- [Unrectified ERP sensitivity](secondary_sensitivities/notebooks/source/01_Unrectified_ERP_Sensitivity.ipynb) tests ERP recovery without zero rectification.
- [Signed and unclipped SPR sensitivity](secondary_sensitivities/notebooks/source/02_SPR_Clipping_and_Signed_Slope_Sensitivity.ipynb) audits clipping and reports signed and unclipped behavioral sensitivity results.

## Source and executed notebooks

Source notebooks are the rerunnable analysis files. They contain the complete Markdown and code but no reference execution state.

Executed notebooks preserve the completed run, including printed checks, tables, and figures. Each executed notebook has the same Markdown, code, cell IDs, and cell order as its source counterpart; only execution counts and outputs differ.

Open an executed notebook when you want to inspect what the analysis produced. Use the source version when you want to reproduce the computation from the public data.

## Repository map

| Path | Contents |
|---|---|
| `notebooks/source/` | Six notebooks in the primary analytical sequence. |
| `notebooks/executed/` | Completed reference runs for those six notebooks. |
| `supporting_same_profile/` | Two same-profile diagnostic notebooks and their outputs. |
| `secondary_sensitivities/` | Two secondary-sensitivity notebooks and their outputs. |
| `outputs/` | ERP, SPR, synthesis, and temporal-compression exports. |
| `paper_figures/` | Eleven manuscript-facing figures and their source map. |
| `config/` | Analysis protocols and runtime input records. |
| `registries/` | Operator, eligibility, and dependency registries. |
| `manifests/claim_to_artifact_manifest.csv` | Manuscript claim-to-notebook-to-output map. |
| `reports/` | Execution, provenance, and release-integrity reports. |
| `run_release.py` | Integrated ten-notebook runner and figure builder. |
| `verify_release.py` | Release and claim-map verifier. |

## Software environment

The release targets Python 3.11. The complete dependency set is recorded in `environment.yml` and `requirements.txt`.

Create the Conda environment:

```bash
conda env create -f environment.yml
conda activate oder-relational-observability
```

Or install the pinned Python packages into an existing environment:

```bash
python -m pip install -r requirements.txt
```

The principal dependencies are NumPy, pandas, SciPy, Matplotlib, MNE, pymatreader, eeglabio, nbformat, nbclient, Jupyter Client, and IPython Kernel.

## Obtain the public data

The source datasets are public but are not redistributed in this repository.

### ERP CORE N400

Download the [ERP CORE data and analysis resources](https://doi.org/10.18115/D5JW4R) from OSF.

Set `ODER_ERP_DATA_ROOT` to the extracted dataset directory containing the participant folders and EEGLAB records.

### Natural Stories

Download or clone [`languageMIT/naturalstories`](https://github.com/languageMIT/naturalstories). The loader accepts either the extracted repository directory or its ZIP archive.

The analysis uses:

- processed reading times under `naturalstories_RTS/`;
- the story-token file under `naturalstories_RTS/`;
- the fixed surprisal artifact `probs/all_stories_gpt3.csv`.

The analyzed Natural Stories archive contains the corpus maintainers' May 2025 correction of a one-position misalignment between SPR reading times and tokens in the original release. Exact reproduction uses the corrected input identities recorded in `supporting_same_profile/outputs/spr/spr_input_manifest.csv`. Run notebook `00B` first: it prints the three resolved source paths and audits their alignment. A checkout with different files is a different input version and should not be expected to reproduce the released values.

The loader stops with a searched-path report if a required file is missing or ambiguous. Detailed provenance is recorded in `reports/PROVENANCE_RECOVERY_REPORT.md`.

## Configure data paths

In PowerShell:

```powershell
$env:ODER_ERP_DATA_ROOT = "C:\path\to\ERP_CORE_N400"
$env:ODER_SPR_DATA_ROOT = "C:\path\to\naturalstories-master.zip"
```

On macOS or Linux:

```bash
export ODER_ERP_DATA_ROOT=/path/to/ERP_CORE_N400
export ODER_SPR_DATA_ROOT=/path/to/naturalstories-master.zip
```

These variables identify local data locations. Operator definitions, predicted directions, splits, resampling procedures, eligibility rules, and reporting checks remain defined by the released analysis.

## Reproduce the analyses

From the repository root, run:

```bash
python run_release.py
```

The runner executes all ten source notebooks in the repository's fixed execution order, writes the executed counterparts, records `reports/notebook_execution_report.csv`, and builds the eleven manuscript-facing figures.

For manual inspection, read the primary scientific sequence as `00A`, `00B`, `01`, `02`, `03`, and `04`. The integrated runner inserts the two supporting same-profile notebooks after `02`, then runs the two secondary sensitivities after `04`, preserving the packaged execution record.

To rerun only the two secondary-sensitivity notebooks:

```bash
python run_release.py --secondary-only
```

## Outputs

| Path | Expected contents |
|---|---|
| `outputs/erp/` | Observer-separated ERP metrics, trial assignments, resampling results, diagnostics, and figures. |
| `outputs/spr/` | Natural Stories partitions, reader-level results, resampling outputs, audits, and figures. |
| `outputs/synthesis/` | Locked cross-surface claim matrix and synthesis outputs. |
| `outputs/phase3/` | ERP temporal-compression results and post-diagnostic tie sensitivity. |
| `supporting_same_profile/outputs/erp/` | ERP operator-grid and same-profile diagnostic artifacts, including the recorded historical temporal-gradient control. |
| `supporting_same_profile/outputs/spr/` | SPR operator-grid and same-profile diagnostic artifacts. |
| `secondary_sensitivities/outputs/erp/` | Unrectified ERP sensitivity results. |
| `secondary_sensitivities/outputs/spr/` | Clipping audit plus signed and unclipped behavioral sensitivity results. |
| `paper_figures/` | Eleven paper-facing figures and `figure_source_map.csv`. |
| `reports/` | Execution, provenance, and release-validation reports. |

## Verify the release

Run the verifier from the repository root:

```bash
python verify_release.py
```

The verifier checks notebook source/executed identity, the integrated execution record, required files, exported schemas and row counts, manuscript-facing numerical values, paper figures, and every row in `manifests/claim_to_artifact_manifest.csv`. It writes:

- `reports/release_integrity_report.csv`;
- `reports/RELEASE_VALIDATION_REPORT.md`.

`PASS` indicates that the declared computational criterion was satisfied. Scientific interpretation follows the claim status and analysis role recorded in the notebook, manuscript, and claim map.

## Analysis scope

This repository reproduces the analyses reported in the paper for the ERP CORE and Natural Stories measurement surfaces. Researchers interested in constructing comparable analyses on other datasets should consult the manuscript's Tier 0A and Tier 0B guidance, which specifies the required observer-level measurement structure and operator conditions.

The released analysis keeps the operator registries, predicted directions, measurement windows and lag positions, split and permutation procedures, transformation rules, eligibility criteria, and manuscript-facing checks fixed. Data locations and output locations are runtime configuration.

Git and the archived release identify the released source; the verifier checks the frozen protocol, required outputs, and manuscript-facing claims.

## Citation and license

Citation metadata are provided in `CITATION.cff`. The code and documentation are released under the MIT License; see `LICENSE`.
