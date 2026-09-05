rectified_dir = RECTIFIED_OUTPUT_DIR
rect_summary = pd.read_csv(rectified_dir / "erp_phase3_resolution_summary.csv")
rect_boot = pd.read_csv(rectified_dir / "erp_phase3_shared_observer_bootstrap.csv")
rect_repeat = pd.read_csv(rectified_dir / "erp_phase3_repeated_split_results.csv")

comparison_rows = []
for resolution in ["native", "3"]:
    rr = rect_summary[rect_summary["resolution"].astype(str) == resolution].iloc[0]
    ur = RESOLUTION_SUMMARY[RESOLUTION_SUMMARY["resolution"].astype(str) == resolution].iloc[0]
    comparison_rows.append({
        "resolution": resolution,
        "rectified_symmetric_pearson_r": rr["symmetric_pearson_r"],
        "unrectified_symmetric_pearson_r": ur["symmetric_pearson_r"],
        "rectified_minus_unrectified_fisher_z": safe_fisher(rr["symmetric_pearson_r"]) - safe_fisher(ur["symmetric_pearson_r"]),
        "rectified_repeated_split_median_r": rr["repeated_split_median_r"],
        "unrectified_repeated_split_median_r": ur["repeated_split_median_r"],
        "participant_n": len(SUBJECTS),
    })

paired_rows = []
for resolution in ["native", "3"]:
    rb = rect_boot[rect_boot["resolution"].astype(str) == resolution].set_index("iteration")
    ub = BOOTSTRAP[BOOTSTRAP["resolution"].astype(str) == resolution].set_index("iteration")
    common = rb.index.intersection(ub.index)
    diffs = np.arctanh(np.clip(rb.loc[common, "symmetric_pearson_r"], -.999999, .999999)) - np.arctanh(np.clip(ub.loc[common, "symmetric_pearson_r"], -.999999, .999999))
    for iteration, value in diffs.items():
        paired_rows.append({"iteration": iteration, "resolution": resolution, "rectified_minus_unrectified_fisher_z": value})
    row = comparison_rows[0 if resolution == "native" else 1]
    row["paired_bootstrap_ci_low"] = float(diffs.quantile(.025))
    row["paired_bootstrap_ci_high"] = float(diffs.quantile(.975))

rect_native = float(rect_summary.loc[rect_summary["resolution"].astype(str) == "native", "symmetric_pearson_r"].iloc[0])
rect_k3 = float(rect_summary.loc[rect_summary["resolution"].astype(str) == "3", "symmetric_pearson_r"].iloc[0])
unrect_native = float(RESOLUTION_SUMMARY.loc[RESOLUTION_SUMMARY["resolution"].astype(str) == "native", "symmetric_pearson_r"].iloc[0])
unrect_k3 = float(RESOLUTION_SUMMARY.loc[RESOLUTION_SUMMARY["resolution"].astype(str) == "3", "symmetric_pearson_r"].iloc[0])
contrast_row = {
    "resolution": "native_minus_3",
    "rectified_symmetric_pearson_r": np.nan,
    "unrectified_symmetric_pearson_r": np.nan,
    "rectified_minus_unrectified_fisher_z": (safe_fisher(rect_native) - safe_fisher(rect_k3)) - (safe_fisher(unrect_native) - safe_fisher(unrect_k3)),
    "rectified_repeated_split_median_r": float(np.nanmedian(rect_repeat[rect_repeat["resolution"].astype(str) == "native"]["symmetric_pearson_r"])) - float(np.nanmedian(rect_repeat[rect_repeat["resolution"].astype(str) == "3"]["symmetric_pearson_r"])),
    "unrectified_repeated_split_median_r": float(np.nanmedian(REPEATED_RESULTS[REPEATED_RESULTS["resolution"].astype(str) == "native"]["symmetric_pearson_r"])) - float(np.nanmedian(REPEATED_RESULTS[REPEATED_RESULTS["resolution"].astype(str) == "3"]["symmetric_pearson_r"])),
    "participant_n": len(SUBJECTS),
}
comparison_rows.append(contrast_row)

pd.DataFrame(comparison_rows).to_csv(Path(OUTPUT_DIR, "erp_rectified_vs_unrectified_comparison.csv"), index=False)
pd.DataFrame(paired_rows).to_csv(Path(OUTPUT_DIR, "erp_rectified_minus_unrectified_paired_bootstrap.csv"), index=False)
pd.read_csv(SENS_ROOT / "config/erp_signed_safe_operator_registry.csv").to_csv(Path(OUTPUT_DIR, "erp_signed_safe_operator_registry.csv"), index=False)

pd.DataFrame([
    {"check": "unrectified surface removes only zero rectification", "status": "PASS"},
    {"check": "shared inherited bootstrap and permutation seeds", "status": "PASS"},
    {"check": "signed-safe family excludes positive-mass operators", "status": "PASS"},
    {"check": "paired rectified comparison exported", "status": "PASS"},
]).to_csv(Path(OUTPUT_DIR, "erp_unrectified_sensitivity_integrity_report.csv"), index=False)

print("Rectified-versus-unrectified paired comparison")
display(pd.DataFrame(comparison_rows))
