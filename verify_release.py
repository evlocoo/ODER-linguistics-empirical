"""Verify frozen records, notebook execution, outputs, and paper-facing values."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import nbformat
import pandas as pd


ROOT = Path(__file__).resolve().parent
TOL = 5e-12


def close(actual: float, expected: float, tol: float = TOL) -> bool:
    return math.isfinite(float(actual)) and abs(float(actual) - expected) <= tol


def notebook_error(path: Path) -> str:
    nb = nbformat.read(path, as_version=4)
    errors = [out for cell in nb.cells if cell.cell_type == "code" for out in cell.get("outputs", []) if out.get("output_type") == "error"]
    counts = [cell.get("execution_count") for cell in nb.cells if cell.cell_type == "code"]
    if errors:
        return f"{len(errors)} error output(s)"
    if not counts or any(value is None for value in counts):
        return "unexecuted code cell(s)"
    if counts != sorted(counts) or len(set(counts)) != len(counts):
        return "execution counts are not strictly increasing"
    return ""


def notebook_sources(path: Path):
    notebook = nbformat.read(path, as_version=4)
    return [(cell.cell_type, cell.source) for cell in notebook.cells]


def verify_notebook_pair(rows, source: Path, target: Path, prefix: str, scientific_status: str):
    if not source.is_file():
        add(rows, f"SOURCE-{prefix}", "source_notebook", "MISSING", "clean", False, scientific_status)
        add(rows, f"EXECUTED-{prefix}", "executed_notebook", "MISSING", "clean", False, scientific_status)
        return
    notebook = nbformat.read(source, as_version=4)
    clean = all(
        cell.get("execution_count") is None and not cell.get("outputs")
        for cell in notebook.cells if cell.cell_type == "code"
    )
    add(rows, f"SOURCE-{prefix}", "source_notebook", clean, True, clean, scientific_status)
    error = notebook_error(target) if target.is_file() else "MISSING"
    add(rows, f"EXECUTED-{prefix}", "executed_notebook", error or "clean", "clean", error == "", scientific_status)
    identical = target.is_file() and notebook_sources(source) == notebook_sources(target)
    add(rows, f"IDENTITY-{prefix}", "notebook_source_identity", identical, True, identical, scientific_status)


def add(rows, check_id, category, actual, expected, passed, scientific_status="computational"):
    rows.append({"check_id": check_id, "category": category, "actual": actual, "expected": expected, "status": "PASS" if passed else "FAIL", "scientific_status": scientific_status})


def main() -> int:
    rows = []
    for source in sorted((ROOT / "notebooks" / "source").glob("*.ipynb")):
        target = ROOT / "notebooks" / "executed" / source.name.replace(".ipynb", "_executed.ipynb")
        verify_notebook_pair(rows, source, target, source.stem, "computational")

    secondary = ROOT / "secondary_sensitivities"
    for source in sorted((secondary / "notebooks" / "source").glob("*.ipynb")):
        target = secondary / "notebooks" / "executed" / source.name.replace(".ipynb", "_executed.ipynb")
        verify_notebook_pair(rows, source, target, f"SECONDARY-{source.stem}", "secondary sensitivity")
    supporting = ROOT / "supporting_same_profile"
    for source in sorted((supporting / "notebooks" / "source").glob("*.ipynb")):
        target = supporting / "notebooks" / "executed" / source.name.replace(".ipynb", "_executed.ipynb")
        verify_notebook_pair(rows, source, target, f"SUPPORTING-{source.stem}", "supporting same-profile diagnostic")

    execution_report = ROOT / "reports" / "notebook_execution_report.csv"
    if execution_report.is_file():
        execution = pd.read_csv(execution_report)
        execution_ok = len(execution) == 10 and (execution["status"] == "PASS").all()
        add(
            rows,
            "RUNNER-10-NOTEBOOKS",
            "integrated_execution",
            f"{int((execution['status'] == 'PASS').sum())}/{len(execution)} PASS",
            "10/10 PASS",
            execution_ok,
            "computational",
        )
    else:
        add(rows, "RUNNER-10-NOTEBOOKS", "integrated_execution", "MISSING", "10/10 PASS", False)
    required = {
        "ERP": ROOT / "outputs" / "erp" / "erp_crossfit_summary.csv",
        "ERP_GEOMETRY": ROOT / "outputs" / "erp" / "geometry_adjusted_excess_summary.csv",
        "ERP_SUPPORTING_DESYNC": supporting / "outputs" / "erp" / "erp_desync_sweep.csv",
        "ERP_SUPPORTING_ROBUSTNESS": supporting / "outputs" / "erp" / "erp_robustness_summary.csv",
        "SPR": ROOT / "outputs" / "spr" / "spr_crossfit_family_summary.csv",
        "SPR_UNSCORED": ROOT / "outputs" / "spr" / "spr_crossfit_unscored_partitions.csv",
        "P3_SUMMARY": ROOT / "outputs" / "phase3" / "erp_phase3_resolution_summary.csv",
        "P3_CONTRAST": ROOT / "outputs" / "phase3" / "erp_phase3_frozen_contrast_summary.csv",
        "P3_IDENT": ROOT / "outputs" / "phase3" / "erp_phase3_metric_identifiability.csv",
        "P3_TIES": ROOT / "outputs" / "phase3" / "erp_phase3_peak_ties.csv",
        "SEC_ERP_COMPARISON": secondary / "outputs" / "erp" / "erp_rectified_vs_unrectified_comparison.csv",
        "SEC_ERP_INTEGRITY": secondary / "outputs" / "erp" / "erp_unrectified_integrity_report.csv",
        "SEC_SPR_PROFILE": secondary / "outputs" / "spr" / "spr_clipping_profile_summary.csv",
        "SEC_SPR_INVALID": secondary / "outputs" / "spr" / "spr_clipping_invalid_profile_coverage.csv",
        "SEC_SPR_SUMMARY": secondary / "outputs" / "spr" / "spr_secondary_sensitivity_summary.csv",
        "SEC_SPR_SIGNED_RESULTS": secondary / "outputs" / "spr" / "spr_signed_safe_crossfit_results.csv",
        "SEC_SPR_NOCLIP_RESULTS": secondary / "outputs" / "spr" / "spr_no_clipping_subset_crossfit_results.csv",
        "SEC_SPR_SIGNED_PERM": secondary / "outputs" / "spr" / "spr_signed_safe_shared_permutation.csv",
        "SEC_SPR_SIGNED_BOOT": secondary / "outputs" / "spr" / "spr_signed_safe_shared_bootstrap.csv",
        "SEC_SPR_NOCLIP_PERM": secondary / "outputs" / "spr" / "spr_no_clipping_subset_shared_permutation.csv",
        "SEC_SPR_NOCLIP_BOOT": secondary / "outputs" / "spr" / "spr_no_clipping_subset_shared_bootstrap.csv",
    }
    paper_figures = [
        "primary/erp_crossfit_stability.png",
        "primary/erp_pooling.png",
        "primary/erp_desynchronization.png",
        "primary/spr_clipped_family.png",
        "secondary/spr_signed_allocation_and_surface_comparison.png",
        "secondary/erp_native_vs_three_bin_focal.png",
        "primary/erp_identifiability.png",
        "primary/erp_rectified_resolution_ladder.png",
        "secondary/erp_unrectified_resolution_ladder.png",
        "appendix_phase3_operator_heatmap.png",
        "figure_5_spr_geometry_null.png",
    ]
    for figure in paper_figures:
        path = ROOT / "paper_figures" / figure
        add(rows, f"PAPER-FIGURE-{figure}", "paper_figure", path.is_file(), True, path.is_file())
    for key, path in required.items():
        add(rows, f"OUTPUT-{key}", "required_output", path.is_file(), True, path.is_file())

    spr_registry_path = ROOT / "registries" / "spr_operator_registry.csv"
    if spr_registry_path.is_file():
        spr_registry = pd.read_csv(spr_registry_path)
        late_cost = spr_registry.loc[
            spr_registry["operator_name"] == "late_minus_early_cost", "formula"
        ]
        formula_ok = len(late_cost) == 1 and late_cost.iloc[0] == "(c1+c2)/2-c0"
        add(
            rows,
            "REGISTRY-SPR-LATE-COST-FORMULA",
            "operator_registry",
            late_cost.iloc[0] if len(late_cost) == 1 else "MISSING_OR_DUPLICATE",
            "(c1+c2)/2-c0",
            formula_ok,
            "release-audited",
        )
    else:
        add(rows, "REGISTRY-SPR-LATE-COST-FORMULA", "operator_registry", "MISSING", "(c1+c2)/2-c0", False)

    phase3_eligibility_path = ROOT / "config" / "phase3_operator_eligibility.csv"
    if phase3_eligibility_path.is_file():
        eligibility = pd.read_csv(phase3_eligibility_path)
        eligible = eligibility[eligibility["phase3_family_role"] == "eligible_family"]
        alias_rows = eligibility[eligibility["localization_metric"] == "localization_centroid"]
        alias_headline = alias_rows["phase2_headline_eligible"].astype(str).str.lower() == "true"
        alias_excluded = (
            len(alias_rows) == 24
            and not alias_headline.any()
            and (alias_rows["phase3_family_role"] == "descriptive_excluded").all()
        )
        add(
            rows,
            "REGISTRY-P3-FORMULA-DISTINCT-FAMILY",
            "operator_registry",
            f"{len(eligibility)} rows; {len(eligible)} eligible",
            "96 rows; 60 eligible",
            len(eligibility) == 96 and len(eligible) == 60,
            "release-audited",
        )
        add(
            rows,
            "REGISTRY-P3-CROSS-NAMESPACE-ALIASES",
            "operator_registry",
            f"{len(alias_rows)} alias rows; eligible={int((alias_rows['phase3_family_role'] == 'eligible_family').sum())}",
            "24 alias rows; eligible=0",
            alias_excluded,
            "release-audited",
        )
    else:
        add(rows, "REGISTRY-P3-FORMULA-DISTINCT-FAMILY", "operator_registry", "MISSING", "96 rows; 60 eligible", False)
        add(rows, "REGISTRY-P3-CROSS-NAMESPACE-ALIASES", "operator_registry", "MISSING", "24 alias rows; eligible=0", False)

    if not all(path.is_file() for path in required.values()):
        write_reports(rows)
        return 1

    erp = pd.read_csv(required["ERP"]).iloc[0]
    locks = [
        ("ERP-r", erp.primary_symmetric_pearson_r, 0.3933467906809612),
        ("ERP-ci-low", erp.bootstrap_ci_low_r, 0.20678303798010722),
        ("ERP-ci-high", erp.bootstrap_ci_high_r, 0.5542657924881933),
        ("ERP-p", erp.corrected_empirical_p, 0.0003999200159968006),
        ("ERP-amp", erp.primary_partial_amplitude_r, 0.4313055502021473),
        ("ERP-spearman", erp.primary_symmetric_spearman_rho, 0.4132785823109967),
        ("ERP-repeated", erp.repeated_split_median_r, 0.3049875105692561),
    ]
    erp_geometry = pd.read_csv(required["ERP_GEOMETRY"]).iloc[0]
    locks += [
        ("ERP-geometry-observed", erp_geometry.observed_median_signed_pearson, 0.7600044134487259),
        ("ERP-geometry-null-median", erp_geometry.null_median, 0.6613377960830154),
        ("ERP-geometry-ci-low", erp_geometry.null_ci_low, 0.5988544870014448),
        ("ERP-geometry-ci-high", erp_geometry.null_ci_high, 0.7294981428714002),
        ("ERP-geometry-p", erp_geometry.corrected_empirical_p, 0.004497751124437781),
        ("ERP-geometry-excess", erp_geometry.geometry_adjusted_excess_z, 0.20103788289940527),
    ]
    supporting_desync = pd.read_csv(required["ERP_SUPPORTING_DESYNC"])
    supporting_aligned = supporting_desync[supporting_desync.shift_ms == 0].iloc[0]
    supporting_shifted = supporting_desync[supporting_desync.shift_ms == 250].iloc[0]
    locks += [
        ("ERP-supporting-desync-aligned", supporting_aligned.median_real_pearson, 0.6195471072867709),
        ("ERP-supporting-desync-250", supporting_shifted.median_desync_pearson, 0.005320999268851956),
        ("ERP-supporting-desync-sign", supporting_shifted.pct_sign_preserved, 31.851851851851855),
    ]
    supporting_robustness = pd.read_csv(required["ERP_SUPPORTING_ROBUSTNESS"])
    formula_distinct = supporting_robustness[
        supporting_robustness.group == "independent_pairs"
    ].iloc[0]
    locks += [
        ("ERP-supporting-distinct-specs", formula_distinct.n_specs, 1400),
        ("ERP-supporting-distinct-median", formula_distinct.median_pearson_r, 0.6008246934066872),
    ]
    spr = pd.read_csv(required["SPR"]).iloc[0]
    locks += [
        ("SPR-partitions", spr.n_partitions_total, 126), ("SPR-scored", spr.n_partitions_scored, 125),
        ("SPR-stratum", spr.minimum_stratum_reader_n, 96), ("SPR-estimates", spr.n_partition_specification_statistics, 1250),
        ("SPR-r", spr.median_symmetric_signed_r, 0.10317626193700846),
        ("SPR-ci-low", spr.bootstrap_ci_low_signed_r, -0.02639116721534552),
        ("SPR-ci-high", spr.bootstrap_ci_high_signed_r, 0.29684254477414557),
        ("SPR-p", spr.emp_p_median_fisher_z, 0.016196760647870425),
        ("SPR-sign", spr.sign_preservation_pct, 88.88000000000001),
        ("SPR-sign-p", spr.emp_p_sign_preservation, 0.0611877624475105),
    ]
    unscored = pd.read_csv(required["SPR_UNSCORED"]).iloc[0]
    add(rows, "SPR-P001", "manuscript_value", f"{unscored.partition_id}:{unscored.common_reader_n}", "P001:19", str(unscored.partition_id) == "P001" and int(unscored.common_reader_n) == 19, "locked")

    p3_summary = pd.read_csv(required["P3_SUMMARY"])
    native = p3_summary[p3_summary.resolution.astype(str) == "native"].iloc[0]
    k3 = p3_summary[p3_summary.resolution.astype(str) == "3"].iloc[0]
    locks += [("P3-native", native.symmetric_pearson_r, 0.3933467906809612), ("P3-K3", k3.symmetric_pearson_r, 0.3963410285171292)]
    contrast = pd.read_csv(required["P3_CONTRAST"])
    con = contrast[contrast.contrast == "native_minus_K3_fisher_z"].iloc[0]
    trend = contrast[contrast.contrast == "finite_resolution_fisher_z_slope_on_log2K"].iloc[0]
    locks += [
        ("P3-dz", con.estimate, -0.0035472675283227395), ("P3-ci-low", con.bootstrap_ci_low, -0.15525933714865486),
        ("P3-ci-high", con.bootstrap_ci_high, 0.1717321716687562), ("P3-p", con.shared_permutation_p_one_sided, 0.5100979804039192),
        ("P3-trend", trend.estimate, -0.010487431223570135), ("P3-trend-p", trend.shared_permutation_p_one_sided, 0.6430713857228554),
    ]
    ident = pd.read_csv(required["P3_IDENT"])
    native_peak = ident[(ident.resolution.astype(str) == "native") & (ident.metric == "peak_latency")]
    k3_peak = ident[(ident.resolution.astype(str) == "3") & (ident.metric == "peak_latency")]
    k3_loc = ident[(ident.resolution.astype(str) == "3") & (ident.metric == "late_minus_early_mean")]
    locks += [
        ("P3-native-distinct", native_peak.n_distinct_values.mean(), 34.5),
        ("P3-K3-distinct", k3_peak.n_distinct_values.mean(), 3.0),
        ("P3-K3-location-native", k3_loc.correlation_with_native.mean(), 0.9886704826732974),
    ]
    for check_id, actual, expected in locks:
        add(rows, check_id, "manuscript_value", actual, expected, close(actual, expected), "frozen" if check_id.startswith("P3") else "locked")

    erp_secondary = pd.read_csv(required["SEC_ERP_COMPARISON"])
    erp_secondary_native = erp_secondary[erp_secondary.resolution.astype(str) == "native"].iloc[0]
    add(rows, "SEC-ERP-unrectified-native", "secondary_value", erp_secondary_native.unrectified_symmetric_pearson_r, 0.329569625130705, close(erp_secondary_native.unrectified_symmetric_pearson_r, 0.329569625130705), "secondary sensitivity")
    add(rows, "SEC-ERP-rectified-native", "secondary_value", erp_secondary_native.rectified_symmetric_pearson_r, 0.3933467906809612, close(erp_secondary_native.rectified_symmetric_pearson_r, 0.3933467906809612), "secondary sensitivity")
    erp_secondary_integrity = pd.read_csv(required["SEC_ERP_INTEGRITY"])
    erp_secondary_pass = len(erp_secondary_integrity) > 0 and (erp_secondary_integrity.status == "PASS").all()
    add(rows, "SEC-ERP-integrity", "secondary_integrity", f"{int((erp_secondary_integrity.status == 'PASS').sum())}/{len(erp_secondary_integrity)}", "all PASS", erp_secondary_pass, "secondary sensitivity")

    profile = pd.read_csv(required["SEC_SPR_PROFILE"]).iloc[0]
    secondary_profile_locks = [
        ("SEC-SPR-valid-profiles", profile.n_fully_valid_profiles, 48218),
        ("SEC-SPR-invalid-profiles", profile.n_invalid_profiles, 166),
        ("SEC-SPR-zero-clipped", profile.fraction_zero_clipped_among_valid, 0.856111825459372),
        ("SEC-SPR-one-clipped", profile.fraction_one_clipped_among_valid, 0.1285826869633747),
        ("SEC-SPR-two-clipped", profile.fraction_two_clipped_among_valid, 0.015305487577253307),
        ("SEC-SPR-three-clipped", profile.fraction_three_clipped_among_valid, 0.0),
        ("SEC-SPR-all-negative", profile.fraction_all_negative_among_valid, 0.0),
        ("SEC-SPR-nonpositive-total", profile.fraction_nonpositive_clipped_total_among_valid, 0.0),
    ]
    for check_id, actual, expected in secondary_profile_locks:
        add(rows, check_id, "secondary_value", actual, expected, close(actual, expected), "secondary sensitivity")
    invalid = pd.read_csv(required["SEC_SPR_INVALID"])
    invalid_pass = int(invalid.n_invalid_profiles.sum()) == 166 and set(invalid.partition_id.astype(str)) == {"P001"}
    add(rows, "SEC-SPR-invalid-P001", "secondary_value", f"{int(invalid.n_invalid_profiles.sum())}:{','.join(sorted(set(invalid.partition_id.astype(str))))}", "166:P001", invalid_pass, "secondary sensitivity")

    secondary_summary = pd.read_csv(required["SEC_SPR_SUMMARY"]).set_index("analysis")
    signed = secondary_summary.loc["signed_safe"]
    noclip = secondary_summary.loc["no_clipping_subset"]
    secondary_spr_locks = [
        ("SEC-SPR-signed-r", signed.median_signed_r, 0.4914918117492471),
        ("SEC-SPR-signed-ci-low", signed.bootstrap_ci_low_signed_r, 0.40733465706909294),
        ("SEC-SPR-signed-ci-high", signed.bootstrap_ci_high_signed_r, 0.5768124059899034),
        ("SEC-SPR-signed-p", signed.pairing_probability, 0.0001999600079984003),
        ("SEC-SPR-signed-sign", signed.sign_preservation_pct, 100.0),
        ("SEC-SPR-signed-sign-p", signed.sign_preservation_probability, 0.022795440911817635),
        ("SEC-SPR-noclip-r", noclip.median_signed_r, 0.205672277706691),
        ("SEC-SPR-noclip-ci-low", noclip.bootstrap_ci_low_signed_r, 0.04435458008048344),
        ("SEC-SPR-noclip-ci-high", noclip.bootstrap_ci_high_signed_r, 0.3626805501668292),
        ("SEC-SPR-noclip-p", noclip.pairing_probability, 0.0001999600079984003),
        ("SEC-SPR-noclip-stratum-min", noclip.common_reader_n_min, 31),
        ("SEC-SPR-noclip-stratum-max", noclip.common_reader_n_max, 33),
    ]
    for check_id, actual, expected in secondary_spr_locks:
        add(rows, check_id, "secondary_value", actual, expected, close(actual, expected), "secondary sensitivity")

    required_columns = {
        "analysis", "stratum_id", "partition_id", "specification_id", "rt_transform",
        "timing_operator", "localization_operator", "predicted_sign", "common_reader_count",
        "a_to_b_pearson_r", "b_to_a_pearson_r", "symmetric_fisher_z",
        "symmetric_signed_r", "sign_preserved",
    }
    for label, results_key, perm_key, boot_key, expected_rows in [
        ("signed", "SEC_SPR_SIGNED_RESULTS", "SEC_SPR_SIGNED_PERM", "SEC_SPR_SIGNED_BOOT", 750),
        ("noclip", "SEC_SPR_NOCLIP_RESULTS", "SEC_SPR_NOCLIP_PERM", "SEC_SPR_NOCLIP_BOOT", 1250),
    ]:
        detail = pd.read_csv(required[results_key])
        columns_pass = required_columns.issubset(detail.columns) and len(detail) == expected_rows
        add(rows, f"SEC-SPR-{label}-detail", "secondary_export", f"rows={len(detail)};columns={len(detail.columns)}", f"rows={expected_rows};required columns", columns_pass, "secondary sensitivity")
        perm = pd.read_csv(required[perm_key])
        boot = pd.read_csv(required[boot_key])
        add(rows, f"SEC-SPR-{label}-permutations", "secondary_export", perm.iteration.nunique(), 5000, int(perm.iteration.nunique()) == 5000, "secondary sensitivity")
        add(rows, f"SEC-SPR-{label}-bootstraps", "secondary_export", boot.iteration.nunique(), 2000, int(boot.iteration.nunique()) == 2000, "secondary sensitivity")

    claim_manifest = ROOT / "manifests" / "claim_to_artifact_manifest.csv"
    claim_table = pd.read_csv(claim_manifest) if claim_manifest.is_file() else pd.DataFrame()
    if claim_table.empty:
        add(rows, "CLAIM-MANIFEST", "claim_manifest", "MISSING", "nonempty manifest", False)
    else:
        for claim in claim_table.itertuples(index=False):
            output_names = [item.strip() for item in str(claim.output_file).split("|")]
            missing_outputs = [name for name in output_names if not (ROOT / name).is_file()]
            source_present = (ROOT / str(claim.source_notebook)).is_file()
            passed = (
                not missing_outputs
                and source_present
                and claim.integrity_status == "PASS"
            )
            add(
                rows,
                f"CLAIM-{claim.claim_id}",
                "claim_manifest",
                f"source={'present' if source_present else 'MISSING'}; outputs={'present' if not missing_outputs else 'MISSING: ' + ' | '.join(missing_outputs)}; status={claim.integrity_status}",
                "source present; outputs present; status=PASS",
                passed,
                str(claim.scientific_status),
            )

    tie_path = ROOT / "outputs" / "phase3" / "erp_phase3_tie_sensitivity.csv"
    tie_script = ROOT / "tools" / "phase3_tie_sensitivity.py"
    tie_expected = {
        "exclude_flat_sub_040": (39, 0.009812646909935385, -0.14568313875094469, 0.18809585817052651, 0.4475104979004199),
        "harmonize_native_flat_tie_to_mean_400ms": (40, 0.009591273868114425, -0.13962710174260373, 0.18281620158193798, 0.4455108978204359),
    }
    tie_pass = tie_path.is_file() and tie_script.is_file()
    tie_actual = "MISSING"
    if tie_pass:
        tie_table = pd.read_csv(tie_path).set_index("sensitivity")
        tie_pass = set(tie_table.index) == set(tie_expected)
        for sensitivity, expected in tie_expected.items():
            if sensitivity not in tie_table.index:
                continue
            observed = tie_table.loc[sensitivity]
            tie_pass = tie_pass and int(observed.n_subjects) == expected[0]
            tie_pass = tie_pass and close(observed.native_minus_k3_fisher_z, expected[1], 1e-12)
            tie_pass = tie_pass and close(observed.bootstrap_ci_low, expected[2], 1e-12)
            tie_pass = tie_pass and close(observed.bootstrap_ci_high, expected[3], 1e-12)
            tie_pass = tie_pass and close(observed.shared_permutation_p_one_sided, expected[4], 1e-12)
            tie_pass = tie_pass and observed.role == "post_diagnostic_sensitivity_primary_unchanged"
        tie_actual = "two sensitivity rows; generator present"
    rows.append({
        "check_id": "P3-TIE1",
        "category": "post_diagnostic_artifact",
        "actual": tie_actual,
        "expected": "recovered combined sensitivity export and generator; values within 1e-12",
        "status": "PASS" if tie_pass else "MISSING",
        "scientific_status": "post-diagnostic; nonblocking",
    })

    sys.path.insert(0,str(ROOT/'notebooks/revision_support/timing'))
    from verify import check
    for key,number in [('reporting','09'),('neural','10'),('reading','11')]:
        try:
            check(key,number)
            detail = 'matched'
        except Exception as exc:
            detail = str(exc)
        add(rows,'TIMING-'+number,'manuscript_and_saved_tables',detail,'matched',detail=='matched')
    write_reports(rows)
    return 0 if all(row["status"] == "PASS" for row in rows) else 1


def write_reports(rows):
    reports = ROOT / "reports"; reports.mkdir(exist_ok=True)
    pd.DataFrame(rows).to_csv(reports / "release_integrity_report.csv", index=False)
    failures = [row for row in rows if row["status"] == "FAIL"]
    missing = [row for row in rows if row["status"] == "MISSING"]
    lines = ["# Release Validation Report", "", "## Computational integrity", "", f"Hard failures: {len(failures)}", f"Unresolved post-diagnostic artifacts: {len(missing)}", "", "## Scientific status", "", "Locked ERP and SPR values, frozen Phase III contrasts, secondary-sensitivity results, and post-diagnostic tie analyses are reported separately. The secondary modules do not replace or alter the locked primary and Phase III records.", "", "## Verifier warnings", ""]
    if failures or missing:
        lines.extend(f"- {row['check_id']}: {row['actual']}" for row in failures + missing)
    else:
        lines.append("- None.")
    lines.extend(["", "## Notebook execution warnings", "",
                  "The verifier checks saved artifacts. Historical kernel output in the original ERP and reading notebooks includes undefined correlations, empty surprisal groups and a pandas deprecation. See the [execution notes](../README.md#historical-execution-notes) for interpretation."])
    (reports / "RELEASE_VALIDATION_REPORT.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


    passed = sum(row["status"] == "PASS" for row in rows)
    message = f"Verification complete: {passed}/{len(rows)} checks passed."
    if failures or missing:
        message += f" {len(failures)} failed, {len(missing)} missing."
    print(message)


if __name__ == "__main__":
    sys.exit(main())
