# Relational Observability of Semantic Timing: Neural Timing Across Trials and Reader Profiles Across Texts

**Computational companion · v1.2.0**

When someone responds late to one set of words, what can we predict about their response to other words? The EEG study follows participants across separate trials. The reading studies follow readers across texts. Open any of the 16 executed notebooks to inspect the results without installing Python. Start with the [trial comparison](notebooks/executed/01_ERP_Observer_Separated_Recovery_executed.ipynb) or the [reading profiles](notebooks/executed/06_UCL_Reading_Profile_Transfer_executed.ipynb).

The [v1.1.0 archive](https://doi.org/10.5281/zenodo.24981737) preserves the earlier analyses. This version extends Notebook 09 and adds Notebooks 10 and 11. The new comparisons are exploratory, mathematical or simulated.

## Quick start: reproduce the revision

Use Python 3.12 and run these commands from the empirical companion directory, which contains this README and `reproduce_revision.py`.

```sh
python -m pip install -r notebooks/revision_support/requirements.txt
python notebooks/revision_support/ucl/fetch_source.py
python reproduce_revision.py
```

Install the dependencies and obtain the UCL publisher supplement once. These steps require internet access unless you already have the packages and the publisher ZIP. To use a local ZIP, run `python notebooks/revision_support/ucl/fetch_source.py --archive PATH_TO_PUBLISHER_ZIP`. Setup verifies the archive’s SHA-256 before preparing the inputs. Setup creates the local reading and participant tables, displayed words, word-bearing predictors and `UCL_Frequency_Sensitivity.zip`. The distributed frequency archive contains only code and references. Keep the cached supplement under `inputs/ucl/` to rerun all twelve stages offline.

For a separate check of the saved outputs, run `python verify_release.py` from the same directory. The runner prints each stage and writes `summary.json` and stage logs under `.revision-runs/<run>/`. See [input sources and reuse terms](SOURCES.md).

## Central findings

- **Whose trials belong together?** Among 40 ERP CORE participants, a later peak on one half went with more late relative to early activity on the other (*r* = .393). Reassigning second halves preserves the group average but changes the pairing. The average alone cannot recover that association. [Participant pairing](notebooks/executed/01_ERP_Observer_Separated_Recovery_executed.ipynb) · [Reassignment](notebooks/executed/07_Reading_Profile_and_ERP_Comparisons_executed.ipynb)
- **How much timing survives averaging?** [Three averages](notebooks/executed/04_ERP_Temporal_Compression_executed.ipynb) gave *r* = .396. Recording the [native peak’s third](notebooks/executed/05_Reading_and_ERP_Extensions_executed.ipynb) gave .445. Adding exact peak time within thirds raised held-out error by 6.87%. With every participant link and window mean fixed, restricted rearrangements gave native correlations from .231 to .608. These are attainable bounds under the specified permutations. [Exact timing](notebooks/executed/10_Exact_Neural_Timing_executed.ipynb)
- **How much can one score retain?** The [Natural Stories comparison](notebooks/executed/02_SPR_Observer_Separated_Recovery_executed.ipynb) motivated tests of two features of slowing across three positions. Displacement measures the change between endpoints. Curvature captures the middle departure. In the [prespecified UCL comparison](notebooks/executed/06_UCL_Reading_Profile_Transfer_executed.ipynb), keeping both features reduced error in predicting a reader’s profile across sentences by **18.32%** against the best fitted single linear combination, which could use all three positions. After adjustment at exact displayed positions the gain over this rank-one model was 2.90%. A [separate test](notebooks/executed/07_Reading_Profile_and_ERP_Comparisons_executed.ipynb) asked about individual word times. There the gain was 0.0164%.
- **What does the middle add?** With [pace measured on separate sentences and displacement known](notebooks/revision_support/reading_three_tests/README.md), adding curvature reduced joint error by 18.42%. With [both endpoint values and input-half pace known](notebooks/executed/11_Middle_Position_and_Matched_Windows_executed.ipynb), adding the middle slope reduced joint error by **14.93%**. Curvature error fell by 26.07% while displacement error rose by 2.86%. Each percentage uses its own baseline error. After adjustment at exact displayed positions the middle-position gain over endpoints and pace was 2.75% with an interval spanning zero. These exploratory comparisons have different baselines.
- **Does a fitted rule travel?** A [rule learned in Natural Stories](notebooks/executed/07_Reading_Profile_and_ERP_Comparisons_executed.ipynb) reduced UCL error by 29.23% against its source-trained single-score competitor. The prespecified test fitted both rules in UCL.
- **Before or after a word?** With [the same five displayed words](notebooks/executed/11_Middle_Position_and_Matched_Windows_executed.ipynb), adjusted downstream changes in log time recurred in both corpora. After subtracting upstream changes, the correlations were .381 in Natural Stories and .134 in UCL. Only the former interval excluded zero.
- **Who did what to whom?** The [proposed role-binding experiment](notebooks/executed/09_Reading_Profiles_and_Role_Binding_executed.ipynb) compares immediate and delayed reports after the same second look. In the analytical example, inferring access loss requires retaining more than about 91.51% of the immediate reporting advantage above guessing. The simulation uses stipulated probabilities. No experimental responses have been collected here.

## Inspect the saved results

Use these three routes to trace a finding from the paper to its calculation.

- **Original analyses.** The [claim-to-artifact manifest](manifests/claim_to_artifact_manifest.csv) maps 22 historical claims to notebook sources and specific result files. The [original notebook sequence](#original-release-ten-notebooks) gives the reading order.
- **Intermediate extensions.** The [revision notebook index](notebooks/revision_support/README.md) pairs source and executed copies for Notebooks 05–07 and 09–11. Start with 05–07 for reading profiles and cross-corpus prediction, then 09 for calibration and the proposed experiment.
- **Newest results.** The seven additional manifest rows point into [outputs/timing/](outputs/timing/). Open [reporting and preparation](outputs/timing/reporting.json) for 09, [exact neural timing](outputs/timing/neural.json) for 10 or [middle slopes and matched windows](outputs/timing/reading.json) for 11. The [analysis guide](notebooks/revision_support/timing/README.md) explains the fields and comparisons.

The [cross-study synthesis](notebooks/executed/03_Cross_Surface_Relational_Synthesis_executed.ipynb) explains why the original EEG and reading estimates are reported separately.

## N400 vertical-blink sensitivity

On the original 40 participants and 4,800 trials, the cross-half correlation after targeted vertical-blink correction was 0.374 at native resolution and 0.415 with three time bins. The revision command tests the correction on synthetic signals and recomputes estimates and intervals from the saved participant scores using the original 2,000 bootstrap draws. The [blink analysis and raw EEG instructions](notebooks/revision_support/vertical_blink/README.md) describe the correction, its limits, and how to regenerate the scores from approximately 2.5 GB of public recordings.

## Reading profiles and role-binding design

The [reading profiles and role-binding companion](notebooks/revision_support/reading_profiles_role_binding/README.md) includes two exploratory UCL analyses, a synthetic single-probe role-binding simulation, and independent verification. Its index links the plans, supplied inputs, scripts, and reference outputs. Read [notebook 09’s saved results](notebooks/executed/09_Reading_Profiles_and_Role_Binding_executed.ipynb), open [its source](notebooks/source/09_Reading_Profiles_and_Role_Binding.ipynb), or run from the empirical companion directory using Python 3.12:

```sh
python -m venv .venv
# Activate .venv, then:
python -m pip install -r notebooks/revision_support/reading_profiles_role_binding/requirements.txt
python notebooks/revision_support/ucl/fetch_source.py
python notebooks/revision_support/reading_profiles_role_binding/reproduce_all.py
```

Outputs go to `notebooks/revision_support/reading_profiles_role_binding/rerun/`; the supplied references stay unchanged. UCL inputs are prepared through the same setup as the full revision. Their environment is separate from the original ten-notebook release described below.

## Reproduction details

Run `python reproduce_revision.py` again to repeat the entire sequence. Before each run, existing generated folders are moved into ignored `.revision-runs/<run>/previous/`; the previous executed Notebook 09 and root validation reports are copied there too. Current results stay at their documented locations. Stage logs and a concise verification summary are saved in `.revision-runs/<run>/`. Run one instance at a time in a checkout.

The command regenerates the saved Notebook 09 and root validation reports, so these tracked records may change with the execution environment. All other temporary analysis outputs and prior-run archives are ignored by Git. The individual commands below remain available for inspecting one analysis. The Python 3.11 environment and ten-notebook runner described later apply to **the original release**, not this revision quick start.

### Individual revision commands

From the empirical companion directory in the Python 3.12 environment above:

```sh
python -m pip install -r notebooks/revision_support/requirements.txt
python notebooks/revision_support/ucl/fetch_source.py
python notebooks/reproduce.py 05 06 07
python notebooks/revision_support/reading_three_tests/reproduce.py
python -c "from pathlib import Path; Path('notebooks/reproduced').mkdir(exist_ok=True)"
python notebooks/revision_support/operator_checks/checks.py --release . --corpus notebooks/revision_support/reading_three_tests/data/naturalstories --output notebooks/reproduced/operator_checks.json
python notebooks/revision_support/operator_checks/verify.py notebooks/reproduced/operator_checks.json
python notebooks/execute_09.py
python notebooks/revision_support/reading_profiles_role_binding/verify_frequency.py
python notebooks/revision_support/reading_profiles_role_binding/reverse_prediction.py
python notebooks/revision_support/reading_profiles_role_binding/test_verification_guard.py
python notebooks/revision_support/vertical_blink/test_blink.py
python notebooks/revision_support/vertical_blink/verify_statistics.py
python notebooks/reproduce.py 10 11
python verify_release.py
```

After dependencies and the UCL supplement are in place, these commands run offline. Notebooks 05–07 write fresh copies to ignored `notebooks/reproduced/`; their distributed reading copies remain in `notebooks/executed/`. The three-test package writes six checked JSON files to its ignored `results/`. Notebook 09 executes its default full-run path and saves `notebooks/executed/09_Reading_Profiles_and_Role_Binding_executed.ipynb`; its computations write to the companion's ignored `rerun/`, which must be empty for a fresh run. The frequency check uses the locally reconstructed frequency archive and separately compares 222 values. Notebooks 10 and 11 save new reading copies under `notebooks/reproduced/`. The new calculations in 09–11 write JSON under `notebooks/reproduced/timing/` and compare against `outputs/timing/`. The root verifier writes its validation reports and retains all original checks.

### Exploratory reverse prediction

[The reverse comparison](notebooks/revision_support/reading_profiles_role_binding/reverse_prediction.py) asks whether current-word predictions improve prediction after the model already has measured displacement, curvature, and usual pace. Its denominator is that profile-plus-pace model's joint held-out loss. For each of 16 partitions it calculates `100 * (1 - augmented_loss / profile_plus_pace_loss)`, then takes the median. The same calculation within each of 499 paired reader-bootstrap draws gives the percentile interval.

The flexible model gives **−3.38% [−19.67%, −0.76%]**; the linear model gives **−3.57% [−17.62%, 0.19%]**. Negative values indicate greater held-out error after adding word predictions. This exploratory reuse of the existing losses is distinct from the original forward comparison. [Its separate reference](notebooks/revision_support/reading_profiles_role_binding/reverse_prediction_expected.json) leaves the eight original reference files and their 2,412-value comparison unchanged.

For context, see the [historical nine-stage runs](notebooks/revision_support/reading_profiles_role_binding/VERIFICATION.md#one-command-referee-workflow) and the [original ten-notebook run](reports/INDEPENDENT_RERUN_REPORT.md). Use the quick start above for the current twelve-stage workflow.

<a id="original-release-where-to-begin"></a>

## Original release: ten notebooks

Read the six primary notebooks in order to follow the measurements from the source data to the cross-trial and cross-text comparisons. The remaining four examine how the choice of measurement affects the results. The [claim map](manifests/claim_to_artifact_manifest.csv) links individual paper claims to their supporting files.

### Primary analytical sequence: six notebooks

| Order | Notebook | Purpose |
|---:|---|---|
| `00A` | [Identify the ERP CORE recordings](notebooks/executed/00A_ERP_Surface_and_Operator_Verification_executed.ipynb) ([source](notebooks/source/00A_ERP_Surface_and_Operator_Verification.ipynb)) | Counts the 40 participant EEG files, records their paths and hashes, and checks the required columns in the EEG measure registry. |
| `00B` | [Identify the Natural Stories inputs](notebooks/executed/00B_SPR_Surface_and_Operator_Verification_executed.ipynb) ([source](notebooks/source/00B_SPR_Surface_and_Operator_Verification.ipynb)) | Locates the reading-time, displayed-word, and token-score files, hashes the input archive or directory, and checks the reading measure registry. |
| `01` | [Pair trial halves by participant](notebooks/executed/01_ERP_Observer_Separated_Recovery_executed.ipynb) ([source](notebooks/source/01_ERP_Observer_Separated_Recovery.ipynb)) | Estimates ERP timing and localization from disjoint trial halves and tests recovery under correct participant pairing. |
| `02` | [Pair story sets by reader](notebooks/executed/02_SPR_Observer_Separated_Recovery_executed.ipynb) ([source](notebooks/source/02_SPR_Observer_Separated_Recovery.ipynb)) | Estimates reader timing and allocation across complementary story partitions and tests the shared reader-pairing null. |
| `03` | [Compare the two recurrence tests](notebooks/executed/03_Cross_Surface_Relational_Synthesis_executed.ipynb) ([source](notebooks/source/03_Cross_Surface_Relational_Synthesis.ipynb)) | Synthesizes the locked observer-separated results from notebooks `01` and `02` without combining their effect sizes. |
| `04` | [Coarsen the EEG time scale](notebooks/executed/04_ERP_Temporal_Compression_executed.ipynb) ([source](notebooks/source/04_ERP_Temporal_Compression.ipynb)) | Tests whether ERP recovery changes when native timing is reduced to progressively coarser temporal representations. |

### Supporting same-profile diagnostics: two notebooks

These notebooks preserve the historical operator grids and the pooling, desynchronization, temporal-gradient, and related measurement-geometry diagnostics. Timing and localization are extracted from the same participant or reader profile. The results help characterize the measured surfaces but do not carry the paper's observer-separated recurrence claim.

- [ERP same-profile diagnostic](supporting_same_profile/notebooks/executed/ODER_ERP_N400_verification_corrected_v2_executed.ipynb) ([source](supporting_same_profile/notebooks/source/ODER_ERP_N400_verification_corrected_v2.ipynb))
- [SPR same-profile diagnostic](supporting_same_profile/notebooks/executed/ODER_SPR_Natural_Stories_verification_corrected_v2_executed.ipynb) ([source](supporting_same_profile/notebooks/source/ODER_SPR_Natural_Stories_verification_corrected_v2.ipynb))

In historical same-profile outputs, `independent_pair` denotes formula-distinct operator pairs after exact-identity, proximity, and cross-namespace-alias exclusions. It does not denote statistically independent data or observer-separated estimation.

### Secondary sensitivities: two notebooks

These notebooks examine alternative measurement choices separately from the locked cross-surface synthesis.

- [Unrectified ERP sensitivity](secondary_sensitivities/notebooks/executed/01_Unrectified_ERP_Sensitivity_executed.ipynb) ([source](secondary_sensitivities/notebooks/source/01_Unrectified_ERP_Sensitivity.ipynb)) tests ERP recovery without zero rectification.
- [Signed and unclipped SPR sensitivity](secondary_sensitivities/notebooks/executed/02_SPR_Clipping_and_Signed_Slope_Sensitivity_executed.ipynb) ([source](secondary_sensitivities/notebooks/source/02_SPR_Clipping_and_Signed_Slope_Sensitivity.ipynb)) audits clipping and reports signed and unclipped behavioral sensitivity results.

## Source and executed notebooks

Source notebooks are the rerunnable analysis files. They contain the complete Markdown and code but no reference execution state.

Executed notebooks preserve the completed run, including printed checks, tables, and figures. Source and executed copies share Markdown, code, cell IDs and cell order.

Open an executed notebook when you want to inspect what the analysis produced. Use the source version when you want to reproduce the computation from the public data.

## Repository map

| Path | Contents |
|---|---|
| `notebooks/source/` | Original primary notebooks and revision notebooks 05–07 and 09–11. |
| `notebooks/executed/` | Completed reading copies with matching source cells. |
| `supporting_same_profile/` | Two same-profile diagnostic notebooks and their outputs. |
| `secondary_sensitivities/` | Two secondary-sensitivity notebooks and their outputs. |
| `outputs/` | ERP, SPR, synthesis, and temporal-compression exports. |
| `paper_figures/` | Eleven manuscript-facing figures and their source map. |
| `config/` | Analysis protocols and runtime input records. |
| `registries/` | Operator, eligibility, and dependency registries. |
| `manifests/claim_to_artifact_manifest.csv` | Manuscript claim-to-notebook-to-output map. |
| `reports/` | Execution, provenance, and release-integrity reports. |
| `reproduce_revision.py` | One-command revision runner; preserves earlier results. |
| `run_release.py` | Original-release ten-notebook runner and figure builder. |
| `verify_release.py` | Release and claim-map verifier. |

## Original-release software environment

The original release targets Python 3.11. The complete dependency set is recorded in `environment.yml` and `requirements.txt`.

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

## Original-release data setup

Rerunning the original ten notebooks requires the upstream ERP CORE and Natural Stories datasets. The revision quick start uses the verified UCL supplement and the included corpus files and derived records.

### ERP CORE N400

Use [ERP CORE N400 on OpenNeuro, ds003068 v1.0.0](https://doi.org/10.18112/openneuro.ds003068.v1.0.0) to match the [frozen input manifest](config/phase3_erp_input_manifest_frozen.csv). The [original ERP CORE resources](https://doi.org/10.18115/D5JW4R) describe the study. For corrected scores see the separate [blink reconstruction](notebooks/revision_support/vertical_blink/README.md).

Set `ODER_ERP_DATA_ROOT` to the extracted dataset directory containing the participant folders and EEGLAB records.

### Natural Stories

Download or clone [`languageMIT/naturalstories`](https://github.com/languageMIT/naturalstories). The loader accepts either the extracted repository directory or its ZIP archive.

The analysis uses:

- processed reading times under `naturalstories_RTS/`;
- the story-token file under `naturalstories_RTS/`;
- the fixed surprisal artifact `probs/all_stories_gpt3.csv`.

The analyzed Natural Stories archive contains the corpus maintainers' May 2025 correction of a one-position misalignment between SPR reading times and tokens in the original release. Exact reproduction uses the corrected input identities recorded in `supporting_same_profile/outputs/spr/spr_input_manifest.csv`. Notebook `00B` prints the three source paths and records the archive or directory hash. Notebook `02` aligns word and token records before estimating reading-time profiles. A checkout with different files is a different input version and should not be expected to reproduce the released values.

The loader stops with a searched-path report if a required file is missing or ambiguous. Detailed provenance is recorded in `reports/PROVENANCE_RECOVERY_REPORT.md`.

## Configure original-release data paths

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

## Reproduce the original-release analyses

From the empirical companion directory, run:

```bash
python run_release.py
```

The runner executes all ten source notebooks in the repository's fixed execution order, writes the executed counterparts, records `reports/notebook_execution_report.csv`, and builds the eleven manuscript-facing figures.

For manual inspection, read the primary scientific sequence as `00A`, `00B`, `01`, `02`, `03`, and `04`. The integrated runner inserts the two supporting same-profile notebooks after `02`, then runs the two secondary sensitivities after `04`, preserving the packaged execution record.

To rerun only the two secondary-sensitivity notebooks:

```bash
python run_release.py --secondary-only
```

The partial run writes `reports/secondary_notebook_execution_report.csv` and `reports/secondary_paper_figure_generation_report.csv`. It skips the paper figures and preserves both full-run reports.

## Outputs

| Path | Expected contents |
|---|---|
| `outputs/timing/` | Neural timing, reading comparisons and reporting constructions in Notebooks 09–11. |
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

Run the verifier from the empirical companion directory:

```bash
python verify_release.py
```

The verifier checks notebook source/executed identity, the integrated execution record, required files, exported schemas and row counts, manuscript-facing numerical values, paper figures, and every row in `manifests/claim_to_artifact_manifest.csv`. It writes:

- `reports/release_integrity_report.csv`;
- `reports/RELEASE_VALIDATION_REPORT.md`.

`PASS` indicates that the declared computational criterion was satisfied. Scientific interpretation follows the claim status and analysis role recorded in the notebook, manuscript, and claim map.

### Historical execution notes

The saved original runs retain their kernel messages. Notebook 01 can encounter undefined correlations for constant waveforms during alignment. The code now skips those shifts and retains the original zero-shift fallback if none qualify. Notebook 02 and the secondary reading analysis encountered empty surprisal groups. These still fail the five-pair rule. The original clipped profile assigns zero there, while the signed diagnostic records an undefined slope. Notebook 04 and the secondary ERP analysis now specify the pandas row axis by name.

A historical `CHECK` calls for scientific interpretation. Missing files and failed computational checks appear separately in the release verifier. The historical `CHECK` labels inside individual notebooks have their own criteria. In the [supporting diagnostics](supporting_same_profile/SUPPORTING_DIAGNOSTIC_SUMMARY.md), sign counts and median correlations can give different answers even when every file reproduces.

## Analysis scope

This repository reproduces the analyses reported in the paper for the ERP CORE, Natural Stories and UCL datasets. Researchers interested in constructing comparable analyses on other datasets should consult the manuscript's Tier 0A and Tier 0B guidance, which specifies the required observer-level measurement structure and operator conditions.

The released analysis keeps the operator registries, predicted directions, measurement windows and lag positions, split and permutation procedures, transformation rules, eligibility criteria, and manuscript-facing checks fixed. Data locations and output locations are runtime configuration.

Git and the archived release identify the released source; the verifier checks the frozen protocol, required outputs, and manuscript-facing claims.

## License

The project’s own code and documentation are released under the [MIT License](LICENSE). The [input notices](SOURCES.md) describe the terms for third-party materials, including the [Natural Stories notice](notebooks/revision_support/reading_three_tests/data/naturalstories/NOTICE.md).
