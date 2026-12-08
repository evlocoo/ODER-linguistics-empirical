# Relational Observability of Semantic Timing: Neural Timing Across Trials and Reader Profiles Across Texts

Two readers can show the same change in slowing from the first word position to the third. Their paths can still differ at the middle word. Does knowing that middle point help predict how the same person will read a different set of sentences?

In the prespecified UCL test, it did. Across 54 readers, a model that used both the endpoint change and the middle word’s departure from a straight line reduced held-out prediction error by **18.32%** compared with the best fitted one-dimensional linear model. When word positions were counted exactly as displayed, the gain was 17.42%. Adjusting that same analysis for word and sentence properties gave 2.90% (95% reader interval −3.77% to 9.77%). How much of it can be attributed specifically to word surprisal remains open. [UCL results and sensitivity analyses](notebooks/revision_support/ucl/README.md)

The EEG analysis asks a related question on a different time scale. In ERP CORE, participants whose relatedness difference wave peaked later on one half of their trials tended to show more late relative to early activity on the other half. Here the repeated measurement is a participant reading new word pairs. In the reading-time analyses it is a reader encountering other texts. [See the cross-half EEG comparison](notebooks/executed/01_ERP_Observer_Separated_Recovery_executed.ipynb).

## Inspect the saved results

- **Follow a reader across texts.** [Start with the Natural Stories story splits](notebooks/executed/02_SPR_Observer_Separated_Recovery_executed.ipynb), then [compare readers whose profiles differ at the middle word](notebooks/executed/05_Reading_and_ERP_Extensions_executed.ipynb). [Inspect the prespecified test on UCL sentences](notebooks/executed/06_UCL_Reading_Profile_Transfer_executed.ipynb). Both models in that test were fitted in UCL. [See what transfers between corpora](notebooks/executed/07_Reading_Profile_and_ERP_Comparisons_executed.ipynb) in the later exploratory comparisons.
- **Follow a participant across trials.** [Compare peak timing on one half with the distribution of activity on the other](notebooks/executed/01_ERP_Observer_Separated_Recovery_executed.ipynb). [Repeat the comparison at coarser time resolutions](notebooks/executed/04_ERP_Temporal_Compression_executed.ipynb). [Read the EEG and reading-time results side by side](notebooks/executed/03_Cross_Surface_Relational_Synthesis_executed.ipynb).
- **Examine what else predicts reading time.** The [three reading tests](notebooks/revision_support/reading_three_tests/README.md) examine lexical and positional profiles, usual speed, and dependency load. [Notebook 09 examines word predictors and the amount of text available to measure a reader’s profile](notebooks/executed/09_Reading_Profiles_and_Role_Binding_executed.ipynb).
- **Inspect the proposed role-binding experiment.** The last part of [Notebook 09](notebooks/executed/09_Reading_Profiles_and_Role_Binding_executed.ipynb) simulates one question per trial about who did what. The reported accuracies are predictions under the specified access and reporting assumptions. The experiment has yet to be run.

For the measurement definitions and supporting checks, see the [original notebook sequence](#original-release-ten-notebooks), the [operator checks](notebooks/revision_support/operator_checks/results.json), and the [vertical-blink analysis](notebooks/revision_support/vertical_blink/README.md). To run the analyses, begin below.

## Quick start: reproduce the revision

Use Python 3.12 and run these commands from the empirical companion directory, which contains this README and `reproduce_revision.py`.

```sh
python -m pip install -r notebooks/revision_support/requirements.txt
python notebooks/revision_support/ucl/fetch_source.py
python reproduce_revision.py
```

Install the dependencies and obtain the UCL publisher supplement once. These steps require internet access unless you already have the packages and the publisher ZIP. To use a local ZIP, run `python notebooks/revision_support/ucl/fetch_source.py --archive PATH_TO_PUBLISHER_ZIP`. Setup verifies the archive’s SHA-256 before preparing the inputs. Keep the cached supplement under `inputs/ucl/` to rerun all eleven stages offline.

The runner prints each stage and writes `summary.json` and stage logs under `.revision-runs/<run>/`. See [input sources and reuse terms](SOURCES.md).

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
python verify_release.py
```

After dependencies and the UCL supplement are in place, these commands run offline. Notebooks 05–07 write fresh copies to ignored `notebooks/reproduced/`; their distributed reading copies remain in `notebooks/executed/`. The three-test package writes six checked JSON files to its ignored `results/`. Notebook 09 executes its default full-run path and saves `notebooks/executed/09_Reading_Profiles_and_Role_Binding_executed.ipynb`; its computations write to the companion's ignored `rerun/`, which must be empty for a fresh run. The frequency check uses the locally reconstructed frequency archive and separately compares 222 values. The root verifier writes its validation reports and retains all original checks.

### Exploratory reverse prediction

[The reverse comparison](notebooks/revision_support/reading_profiles_role_binding/reverse_prediction.py) asks whether current-word predictions improve prediction after the model already has measured displacement, curvature, and usual pace. Its denominator is that profile-plus-pace model's joint held-out loss. For each of 16 partitions it calculates `100 * (1 - augmented_loss / profile_plus_pace_loss)`, then takes the median. The same calculation within each of 499 paired reader-bootstrap draws gives the percentile interval.

The flexible model gives **−3.38% [−19.67%, −0.76%]**; the linear model gives **−3.57% [−17.62%, 0.19%]**. Negative values indicate greater held-out error after adding word predictions. This exploratory reuse of the existing losses is distinct from the original forward comparison. [Its separate reference](notebooks/revision_support/reading_profiles_role_binding/reverse_prediction_expected.json) leaves the eight original reference files and their 2,412-value comparison unchanged.

For context, see the [historical nine-stage runs](notebooks/revision_support/reading_profiles_role_binding/VERIFICATION.md#one-command-referee-workflow) and the [original ten-notebook run](reports/INDEPENDENT_RERUN_REPORT.md). Use the quick start above for the current eleven-stage workflow.

<a id="original-release-where-to-begin"></a>

## Original release: ten notebooks

Read the six primary notebooks in order to follow the measurements from the source data to the cross-trial and cross-text comparisons. The remaining four examine how the choice of measurement affects the results. The [claim map](manifests/claim_to_artifact_manifest.csv) links individual paper claims to their supporting files.

### Primary analytical sequence: six notebooks

| Order | Notebook | Purpose |
|---:|---|---|
| `00A` | [Identify the ERP CORE recordings](notebooks/source/00A_ERP_Surface_and_Operator_Verification.ipynb) | Counts the 40 participant EEG files, records their paths and hashes, and checks the required columns in the EEG measure registry. |
| `00B` | [Identify the Natural Stories inputs](notebooks/source/00B_SPR_Surface_and_Operator_Verification.ipynb) | Locates the reading-time, displayed-word, and token-score files, hashes the input archive or directory, and checks the reading measure registry. |
| `01` | [Pair trial halves by participant](notebooks/source/01_ERP_Observer_Separated_Recovery.ipynb) | Estimates ERP timing and localization from disjoint trial halves and tests recovery under correct participant pairing. |
| `02` | [Pair story sets by reader](notebooks/source/02_SPR_Observer_Separated_Recovery.ipynb) | Estimates reader timing and allocation across complementary story partitions and tests the shared reader-pairing null. |
| `03` | [Compare the two recurrence tests](notebooks/source/03_Cross_Surface_Relational_Synthesis.ipynb) | Synthesizes the locked observer-separated results from notebooks `01` and `02` without combining their effect sizes. |
| `04` | [Coarsen the EEG time scale](notebooks/source/04_ERP_Temporal_Compression.ipynb) | Tests whether ERP recovery changes when native timing is reduced to progressively coarser temporal representations. |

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
| `notebooks/source/` | Original primary notebooks and revision notebooks 05–07 and 09. |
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

Download the [ERP CORE data and analysis resources](https://doi.org/10.18115/D5JW4R) from OSF.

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

Run the verifier from the empirical companion directory:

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

## License

The project’s own code and documentation are released under the [MIT License](LICENSE). The [input notices](SOURCES.md) describe the terms for third-party materials, including the [Natural Stories notice](notebooks/revision_support/reading_three_tests/data/naturalstories/NOTICE.md).
