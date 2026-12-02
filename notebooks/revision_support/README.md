# Empirical revision notebooks

| Analysis | Source | Executed |
|---|---|---|
| Natural Stories prediction and ERP peak quantization | [Notebook 05](../source/05_Reading_and_ERP_Extensions.ipynb) | [Results](../executed/05_Reading_and_ERP_Extensions_executed.ipynb) |
| Independent UCL reading-profile prediction | [Notebook 06](../source/06_UCL_Reading_Profile_Transfer.ipynb) | [Results](../executed/06_UCL_Reading_Profile_Transfer_executed.ipynb) |
| Cross-corpus transport and timing measurements | [Notebook 07](../source/07_Reading_Profile_and_ERP_Comparisons.ipynb) | [Results](../executed/07_Reading_Profile_and_ERP_Comparisons_executed.ipynb) |

Notebook 05 uses the derived measurements in the empirical review directory or in the [v1.0.0 release](https://doi.org/10.5281/zenodo.22348751). Set `SEMANTIC_TIMING_RELEASE` if the release is elsewhere. Notebook 06 obtains the original UCL data from the publisher or reads the two original text files from `UCL_DATA_DIR`. Its [study files](ucl/README.md) include the fixed predictor table, the internal analysis protocol, and the reference outputs. The accompanying [operator checks](operator_checks/README.md) cover additional lag, clipping, and ERP pairing sensitivities.

Use Python 3.12 and install `requirements.txt` from this directory in the notebook's environment. Launch from the empirical review directory or open either notebook in Jupyter.

Notebook 07 reproduces the six exploratory comparisons and the earlier measurement checks. Its [calculations and reference values](profile_analyses/) use the same versioned inputs as the preceding notebooks.

To execute just the follow-ups, run `python notebooks/reproduce.py 07` from the empirical companion directory. The source notebook can also be run directly in Jupyter. Set `SEMANTIC_TIMING_RELEASE` to the v1.0.0 release directory when its derived tables are stored separately. For offline use, set `UCL_DATA_DIR` to the directory containing the two original self-paced reading text files. If those records are absent, the UCL fetch script retrieves the publisher’s archived supplement.
