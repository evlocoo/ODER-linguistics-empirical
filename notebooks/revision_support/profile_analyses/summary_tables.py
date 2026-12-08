"""Build notebook tables from the JSON files produced in the current run."""
import json
from pathlib import Path

import pandas as pd


def _read(directory, filename="results.json"):
    return json.loads((directory / filename).read_text(encoding="utf-8"))


def _estimates(rows, estimate="Error reduction (%)", digits=2, factor=100):
    """Format a point estimate with its paired, participant-bootstrap interval."""
    def number(x):
        return f"{factor * x:.{digits}f}".replace("-", "−")

    records = [(label, number(point), f"[{number(lo)}, {number(hi)}]")
               for label, (point, lo, hi) in rows]
    return pd.DataFrame(records, columns=["Comparison", estimate, "95% interval"]).set_index("Comparison")


def _transfer(directory):
    result = _read(directory)
    estimator = result["estimators"].index("full vs source rank1")
    held_out = []
    for target, metric in [("Each reader’s profile", "absolute prediction"),
                           ("Differences between readers", "all pairwise reader differences")]:
        j = result["metrics"].index(metric)
        held_out.append((target, [result["point"][estimator][j],
                                  result["ci"][0][estimator][j],
                                  result["ci"][1][estimator][j]]))

    surface = _read(directory, "surfaces.json")
    for label, target in [("Each profile, exact displayed-word offsets", "exact"),
                          ("Each profile, adjusted exact-offset slopes", "adjusted")]:
        i = surface["order"].index(target)
        j = result["metrics"].index("absolute prediction")
        held_out.append((label, [surface["point"][i][estimator][j],
                                 surface["ci"][0][i][estimator][j],
                                 surface["ci"][1][i][estimator][j]]))

    shrinkage = _read(directory, "persistence.json")
    rules = []
    for label, key in [("Common shrinkage vs one-coordinate rule", "common shrinkage vs rank one"),
                       ("Unrestricted two-coordinate rule vs common shrinkage", "full vs common source shrinkage")]:
        i = shrinkage["labels"].index(key)
        rules.append((label, [shrinkage["points"][i], shrinkage["ci"][0][i], shrinkage["ci"][1][i]]))

    rule_caption = "Applying the same shrinkage to both coordinates"
    if "common_shrinkage" in shrinkage:
        rule_caption += f" (source-fitted multiplier {shrinkage['common_shrinkage']:.3f})"
    return {"UCL error reduction for two coordinates versus one, with both rules fitted in Natural Stories":
                _estimates(held_out),
            rule_caption: _estimates(rules)}


def _items(directory):
    data = _read(directory)
    rows = []
    for i, (label, key) in enumerate([("Different training and test sentence pools", "disjoint_gain"),
                                      ("Shared sentence pools at the same measurement depth", "same_pool_gain")]):
        rows.append((label, [data[key], data["percentiles_reader"][0][i], data["percentiles_reader"][1][i]]))
    difference = [data["material_minus_same"], *data["interval_difference"]]
    return {"UCL two-coordinate gain over one coordinate on held-out readers": _estimates(rows),
            "Paired comparison of sentence-pool designs":
                _estimates([("Different pools minus shared pools", difference)], estimate="Gain difference (pp)")}


def _adjust(directory):
    gains = _read(directory, "paired.json")
    targets = [("Exact-offset profile", gains["exact"]),
               ("Component aligned with word properties and position", gains["aligned"]),
               ("Residual component, original denominator", gains["orthogonal"]),
               ("Residual component, adjusted-slope denominator", gains["partial"])]
    differences = [("Aligned minus residual, original denominator", gains["aligned minus orthogonal"]),
                   ("Adjusted minus original denominator for the residual", gains["partial minus orthogonal"])]
    precision = _read(directory, "precision.json")
    ratios = pd.DataFrame(
        {"Median adjusted/exact standard-error ratio": [
            f"{value:.3f}" for value in precision["adjusted_to_exact_se_median"]]},
        index=pd.Index(["Endpoint displacement", "Middle-word curvature"], name="Coordinate"))
    return {"UCL two-coordinate gain over one coordinate for each target": _estimates(targets),
            "Paired differences in predictive gain": _estimates(differences, estimate="Gain difference (pp)"),
            "Within-reader precision with standard errors clustered by sentence": ratios}


def _speed(directory):
    data = _read(directory)
    models = data["models"]
    rows = []
    for label, degree, key in [
            ("Two coordinates vs one, without speed", "0", "full_vs_rank1"),
            ("Speed plus two coordinates vs speed alone", "1", "full_vs_nuisance"),
            ("Speed plus two coordinates vs speed plus one coordinate", "1", "full_vs_rank1"),
            ("Quadratic speed terms plus two coordinates vs the same terms plus one", "2", "full_vs_rank1")]:
        gain = models[degree][key]
        rows.append((label, [gain["point"], gain["lo"], gain["hi"]]))
    return {f"Profile prediction using {data['n_speed_sentences']} separate sentences to estimate speed":
                _estimates(rows)}


def _erp(directory):
    data = _read(directory)
    rectified = data["rectified"]
    comparisons = [("Contiguous thirds vs interleaved groups", rectified["gain_contiguous_over_mixed"]),
                   ("Contiguous thirds vs the training mean", rectified["gain_contiguous_over_mean_only"]),
                   ("Contiguous thirds vs interleaved groups, unrectified response",
                    data["unrectified"]["gain_contiguous_over_mixed"])]
    groups = []
    for label, key in [("Contiguous thirds", "contiguous"), ("Interleaved groups", "mixed")]:
        values = rectified[key]
        a, b = values["category_counts_A_B"]
        groups.append((label, ", ".join(map(str, a)), ", ".join(map(str, b)), f"{values['kappa']:.3f}"))
    agreement = pd.DataFrame(groups, columns=["Peak-time grouping", "Counts in half A (groups 1, 2, 3)",
                                              "Counts in half B (groups 1, 2, 3)", "Cohen’s κ"]).set_index("Peak-time grouping")
    return {"Predicting opposite-half late-minus-early voltage for a held-out participant": _estimates(comparisons),
            "Peak category occupancy and agreement across trial halves, rectified response": agreement}


def _words(directory):
    data = _read(directory)
    def triple(i):
        return [data["point"][i], data["interval"][0][i], data["interval"][1][i]]

    mse_gains = [("Two coordinates vs no profile terms", triple(0)),
                 ("Two coordinates vs one coordinate", triple(1))]
    rmse_diffs = [("Two coordinates vs one coordinate", triple(3))]
    return {f"Mean squared log-time error across {data['word_responses']:,} word responses":
                _estimates(mse_gains, digits=4),
            "Absolute change in root mean squared log-time error":
                _estimates(rmse_diffs, estimate="Reduction (log-time units)", digits=7, factor=1)}


def _measure(directory):
    result = _read(directory)
    r, e = result["reading"], result["erp"]
    correlations = []
    for label, key in [("Six allocation specifications, signed slopes", "signed"),
                       ("Same six specifications, slopes clipped at zero", "clipped"),
                       ("Four peak-based specifications, signed slopes", "restricted_peak_pairs")]:
        correlations.append((label, [r[key]["r"], *r[key]["ci95"]]))
    clipping = [r["clipped_minus_signed_r"], *r["clipped_minus_signed_ci95"]]
    correlations_table = _estimates(correlations, estimate="Family median r", digits=3, factor=1)
    peak_rows = [("Native timing, original participant pairing", e["native_r"]),
                 (f"Native timing, intact second halves reassigned (permutation {e['permutation_iteration']})",
                  e["first_intact_B_permutation_r"]),
                 ("Three waveform bins, original participant pairing", e["three_waveform_bins_r"])]
    peaks = pd.DataFrame([(label, f"{value:.3f}") for label, value in peak_rows],
                         columns=["Measurement", "Cross-half r"]).set_index("Measurement")
    contrast = [e["native_minus_three_fisher_z"], *e["native_minus_three_fisher_z_ci95"]]
    return {f"Timing and allocation across {r['story_splits']} story partitions, {r['readers']} readers":
                correlations_table,
            "Paired effect of clipping with the allocation formulas held fixed":
                _estimates([("Clipped minus signed", clipping)], estimate="Difference in r", digits=4, factor=1),
            "Participant pairing and timing resolution in ERP CORE": peaks,
            "Paired resolution comparison under the original participant pairing":
                _estimates([("Native timing minus three waveform bins", contrast)],
                           estimate="Difference in Fisher z", digits=4, factor=1)}


def tables(section, root):
    """Return caption → DataFrame for one analysis subdirectory."""
    builders = {"measure": _measure, "transfer": _transfer, "items": _items, "adjust": _adjust,
                "speed": _speed, "erp": _erp, "words": _words}
    return builders[section](Path(root) / section)
