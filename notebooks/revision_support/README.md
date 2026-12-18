# Empirical revision notebooks

| Analysis | Source | Executed |
|---|---|---|
| Natural Stories prediction and ERP peak quantization | [Notebook 05](../source/05_Reading_and_ERP_Extensions.ipynb) | [Results](../executed/05_Reading_and_ERP_Extensions_executed.ipynb) |
| Independent UCL reading-profile prediction | [Notebook 06](../source/06_UCL_Reading_Profile_Transfer.ipynb) | [Results](../executed/06_UCL_Reading_Profile_Transfer_executed.ipynb) |
| Cross-corpus transport and timing measurements | [Notebook 07](../source/07_Reading_Profile_and_ERP_Comparisons.ipynb) | [Results](../executed/07_Reading_Profile_and_ERP_Comparisons_executed.ipynb) |
| Exploratory UCL comparisons and simulated role binding | [Notebook 09](../source/09_Reading_Profiles_and_Role_Binding.ipynb) | [Results](../executed/09_Reading_Profiles_and_Role_Binding_executed.ipynb) |
| Exact peak timing and rearrangements | [Notebook 10](../source/10_Exact_Neural_Timing.ipynb) | [Results](../executed/10_Exact_Neural_Timing_executed.ipynb) |
| Middle slopes and matched windows | [Notebook 11](../source/11_Middle_Position_and_Matched_Windows.ipynb) | [Results](../executed/11_Middle_Position_and_Matched_Windows_executed.ipynb) |
| Vertical-blink correction and score verification | [Blink checks](vertical_blink/README.md) | [Paired results](vertical_blink/results/paired_results.json) |

Notebook 05 uses the derived measurements in the empirical companion directory or in the [v1.0.0 release](https://doi.org/10.5281/zenodo.22348751). Set `SEMANTIC_TIMING_RELEASE` if the release is elsewhere. Notebook 06 uses the publisher inputs prepared by the [root quick start](../../README.md#quick-start-reproduce-the-revision). Its [study files](ucl/README.md) include fixed numerical predictors, the analysis protocol, and reference outputs. The accompanying [operator checks](operator_checks/README.md) cover additional lag, clipping, and ERP pairing sensitivities.

Use Python 3.12 and install `requirements.txt` from this directory in the notebook's environment. Launch from the empirical companion directory or open Notebook 05, 06, 07, 09, 10, or 11 in Jupyter using the source links above.

Notebook 07 reproduces the six exploratory comparisons and the earlier measurement checks. Its [calculations and reference values](profile_analyses/) use the same versioned inputs as the preceding notebooks.

To execute just the follow-ups, run `python notebooks/reproduce.py 07` from the empirical companion directory. The source notebook can also be run directly in Jupyter. Set `SEMANTIC_TIMING_RELEASE` to the v1.0.0 release directory when its derived tables are stored separately. Prepare the UCL inputs once using the root quick start, then run this notebook offline.
