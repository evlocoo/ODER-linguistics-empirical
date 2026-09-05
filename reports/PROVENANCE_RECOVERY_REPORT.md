# Provenance Recovery Report

## Methods-ready ERP summary

The ERP analysis used the raw continuous ERP CORE N400 dataset from OpenNeuro (`ds003068`, version `1.0.0`; dataset DOI `10.18112/openneuro.ds003068.v1.0.0`). ERP CORE is described by Kappenman et al. (2021; DOI `10.1016/j.neuroimage.2020.117465`). Data were acquired at 1024 Hz with a BioSemi ActiveTwo system and CMS reference. The BIDS metadata reports no acquisition software filter. The analysis loader did not filter or resample the data. It selected numeric event codes beginning with `21` (expected) or `22` (unexpected), extracted complete -200 to 800 ms epochs, averaged `FCz`, `Cz`, `CPz`, and `Pz` within trial, and subtracted the -200 to 0 ms baseline. All 40 participants contributed 60 expected and 60 unexpected trials. The locked seed `2026071221` assigned 30 trials per condition to each half.

## Appendix B ERP provenance

- Source release: OpenNeuro `ds003068 v1.0.0`.
- Dataset DOI: `10.18112/openneuro.ds003068.v1.0.0`.
- Canonical article: Kappenman et al. (2021), DOI `10.1016/j.neuroimage.2020.117465`.
- Acquisition: BioSemi ActiveTwo; 1024 Hz; CMS reference; 60 Hz power line; 30 EEG and 3 EOG channels.
- Distributed files: BIDS `DatasetType=raw`, continuous EEGLAB `.set/.fdt`. The EEGLAB history records channel-selection and external-channel repair commands during BIDS preparation; no ICA weights are present. `SoftwareFilters` is `n/a`.
- Loader transformations: no resampling, no filtering, no ICA, and no trial rejection beyond event-family membership and complete epoch bounds. Baseline subtraction is applied to the four-channel trial waveform. Because channel averaging and baseline subtraction are linear, their order does not change the resulting waveform.
- Eligibility: event prefixes `21` and `22`; complete -200 to 800 ms epoch; all 40 participants retained; 60 trials in each condition.
- Analysis environment: Python 3.11.12, NumPy 1.26.4, pandas 3.0.3, SciPy 1.17.1, Matplotlib 3.9.0, MNE-Python 1.12.1, pymatreader 1.2.3, eeglabio 0.1.3, nbformat 5.10.4, nbclient 0.10.2, jupyter_client 8.6.3, ipykernel 6.29.5.
- Analysis protocol: `ODER_RETRIEVAL_GEOMETRY_EXTENSION_V2`.
- Public release tag/commit: recorded by the repository release when published.
- Split registry: `outputs/erp/erp_crossfit_split_registry.csv`.
- Split registry SHA-256: `6f36426ac4b960b79b779825017df605952f997a3338b991c3cbb7d0da23e56a`.
- Fixed trial assignments: `outputs/erp/erp_primary_locked_trial_indices.csv`.
- Fixed trial-assignment SHA-256: `ea906febbf4ea8e1cbc9b0c1a3b7d97ee136ce2e305a913fee741141c4273c93`.
- Assignment audit: 4,800 trial rows; all 80 participant-condition half pairs reproduce the registry's event-index hashes.

## Methods-ready SPR summary

The self-paced reading analysis used Natural Stories processed reading times and the fixed surprisal artifact `probs/all_stories_gpt3.csv` (SHA-256 `6ccee02c20a688d5f7e69a023025d725e8fb06d87e2c7f997b399384c200a0ad`). The artifact contains token log probabilities from `davinci:2020-05-03`, obtained in ten story-specific legacy Completion records on 2021-02-26 between 16:52:25 and 16:52:37 UTC. GPT tokens were aligned greedily to displayed words within story, preserving case and punctuation and stripping only GPT tokens' leading spaces. Display-word surprisal was computed as the negative sum of its finite subtoken log probabilities. The audit yielded 10,255 exact alignments, one edit-distance-one alignment, and no failures across 10,256 display tokens.

## Appendix B SPR provenance

- Corpus repository: `https://github.com/languageMIT/naturalstories`.
- Corpus article: Futrell et al. (2021), DOI `10.1007/s10579-020-09503-7`.
- Supplied archive commit: unavailable. The `master` archive contains no commit identifier. The archive itself is fixed by SHA-256 `9479ae0adaa7d7698ce93ed46b12a9d921086586e0ac9724e436c0af0265a801`.
- Surprisal source: `probs/all_stories_gpt3.csv`, 1,111,744 bytes.
- Surprisal SHA-256: `6ccee02c20a688d5f7e69a023025d725e8fb06d87e2c7f997b399384c200a0ad`.
- Model checkpoint: `davinci:2020-05-03` on all 12,373 GPT-token rows.
- Tokenizer: exact returned API token strings are preserved. The tokenizer library and version are not encoded in the artifact.
- Scoring interface: the `cmpl-*` identifiers support identification as the legacy OpenAI Completions interface. The client-library version, explicit API version, and request parameters were not preserved.
- Scoring time: 2021-02-26, 16:52:25-16:52:37 UTC.
- Context handling: one completion record per story; story offsets restart at zero; each complete story contains 1,156-1,359 GPT tokens; no truncation is visible in the aligned artifact.
- Beginning of story: each story's first GPT token has missing log probability. First display words consisting of one GPT token therefore receive missing surprisal. For multi-subtoken first words, the implementation sums the remaining finite subtokens, so their values exclude the unscored initial subtoken.
- Case and punctuation: exact, case-sensitive display-token matching with punctuation retained; only leading spaces are stripped from GPT tokens. The sole approximate match is story 2, zone 749, `peaked`.
- Log base: not explicitly recorded in the CSV. The implementation performs no base conversion. Treating OpenAI API log probabilities as natural logs yields surprisal in nats; this convention should be stated rather than attributed to an explicit file field.
- Subtoken aggregation: sum finite GPT-token log probabilities within each aligned display word, then multiply by -1.
- Portable source path: `${ODER_SPR_DATA_ROOT}/probs/all_stories_gpt3.csv` or the corresponding archive member.

## Fields that remain unavailable

1. Natural Stories source commit for the supplied archive.
2. Exact GPT tokenizer package/version.
3. OpenAI client library, API version header, and original request parameters.
4. A file-level declaration of logarithm base.
5. Public analysis release tag or Git commit until the repository release is published.

These fields should be labeled unavailable, not inferred more strongly than the artifact permits.
