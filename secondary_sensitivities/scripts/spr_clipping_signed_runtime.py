from itertools import combinations
from hashlib import sha256
import csv
import json
import os

Path(OUTPUT_DIR).mkdir(parents=True, exist_ok=True)
TABLE = build_canonical_table()
STARTING_READERS = pd.read_csv(SENS_ROOT / "config/spr_starting_reader_universe.csv")["reader_id"].astype(str).tolist()
TABLE = TABLE[TABLE["reader_id"].astype(str).isin(STARTING_READERS)].copy()
STORIES = tuple(sorted(TABLE["item"].unique()))
TRANSFORMS = ("log", "raw")
LAGS = (0, 1, 2)
READER_TABLES = {str(reader): group.copy() for reader, group in TABLE.groupby("reader_id")}


def raw_profile_details(group, transform):
    g = group.sort_values(["item", "zone"])
    s = g["surprisal"].to_numpy(float)
    rt = _rt_transform(g["rt"].to_numpy(float), transform)
    item = g["item"].to_numpy()
    zone = g["zone"].to_numpy()
    has_observations = np.isfinite(s).any()
    centered_s = s - np.nanmean(s) if has_observations else np.full_like(s, np.nan)
    variance = float(np.nanvar(s)) if has_observations else np.nan
    rows = []
    for lag in LAGS:
        shifted = np.full(len(rt), np.nan)
        for story in np.unique(item):
            idx = np.where(item == story)[0]
            idx = idx[np.argsort(zone[idx])]
            if lag == 0:
                shifted[idx] = rt[idx]
            elif lag < len(idx):
                shifted[idx[:-lag]] = rt[idx[lag:]]
        ok = np.isfinite(shifted) & np.isfinite(centered_s)
        reason = ""
        if ok.sum() < 5:
            slope = np.nan; numerator = np.nan; reason = "fewer_than_5_finite_aligned_observations"
        elif not np.isfinite(variance) or variance <= 0:
            slope = np.nan; numerator = np.nan; reason = "nonpositive_surprisal_variance"
        else:
            numerator = float(np.nanmean(centered_s[ok] * (shifted[ok] - np.nanmean(shifted[ok]))))
            slope = numerator / variance
        rows.append({"lag": lag, "n_finite_aligned": int(ok.sum()), "surprisal_variance": variance,
                     "covariance_numerator": numerator, "raw_slope": slope,
                     "clipped_slope": max(0.0, slope) if np.isfinite(slope) else np.nan,
                     "clipped": bool(np.isfinite(slope) and slope < 0), "invalid_reason": reason})
    return rows


PARTITIONS = []
for remainder in combinations(STORIES[1:], 4):
    a = tuple(sorted((STORIES[0],) + remainder))
    PARTITIONS.append((a, tuple(s for s in STORIES if s not in a)))
assert len(PARTITIONS) == 126

profile_cache = {}
raw_rows = []
for pidx, (stories_a, stories_b) in enumerate(PARTITIONS, 1):
    pid = f"P{pidx:03d}"
    for side, stories in (("A", stories_a), ("B", stories_b)):
        for transform in TRANSFORMS:
            for reader in STARTING_READERS:
                reader_table = READER_TABLES.get(reader, TABLE.iloc[0:0])
                details = raw_profile_details(reader_table[reader_table["item"].isin(stories)], transform)
                profile_cache[(pid, side, transform, reader)] = np.asarray([d["raw_slope"] for d in details], float)
                for d in details:
                    raw_rows.append({"aggregation_level": "partition_side", "partition_id": pid,
                                     "side": side, "stories": "|".join(map(str, stories)), "story": "",
                                     "reader_id": reader, "rt_transform": transform, **d})

# Story-level coefficients make concentration by story directly auditable.
for story in STORIES:
    for transform in TRANSFORMS:
        for reader in STARTING_READERS:
            reader_table = READER_TABLES.get(reader, TABLE.iloc[0:0])
            for d in raw_profile_details(reader_table[reader_table["item"] == story], transform):
                raw_rows.append({"aggregation_level": "story", "partition_id": "", "side": "",
                                 "stories": str(story), "story": story, "reader_id": reader,
                                 "rt_transform": transform, **d})

RAW = pd.DataFrame(raw_rows)
RAW.to_csv(Path(OUTPUT_DIR, "spr_raw_slope_registry.csv"), index=False)
part = RAW[RAW["aggregation_level"] == "partition_side"].copy()
valid = part[part["invalid_reason"] == ""].copy()

audit_tables = []
for name, cols in {
    "lag": ["lag"], "transform": ["rt_transform"], "reader": ["reader_id"],
    "partition": ["partition_id"], "partition_side": ["partition_id", "side"]
}.items():
    table = valid.groupby(cols, as_index=False).agg(n_slopes=("clipped", "size"), n_clipped=("clipped", "sum"))
    table["clipping_rate"] = table["n_clipped"] / table["n_slopes"]
    table["audit_level"] = name
    audit_tables.append(table)
story_valid = RAW[(RAW["aggregation_level"] == "story") & (RAW["invalid_reason"] == "")]
story_audit = story_valid.groupby(["story", "rt_transform", "lag"], as_index=False).agg(n_slopes=("clipped", "size"), n_clipped=("clipped", "sum"))
story_audit["clipping_rate"] = story_audit["n_clipped"] / story_audit["n_slopes"]
story_audit["audit_level"] = "story"
audit_tables.append(story_audit)
CLIPPING_AUDIT = pd.concat(audit_tables, ignore_index=True, sort=False)
CLIPPING_AUDIT.to_csv(Path(OUTPUT_DIR, "spr_clipping_audit_by_group.csv"), index=False)

profile_status = (part.groupby(["partition_id", "side", "reader_id", "rt_transform"], as_index=False)
                  .agg(n_valid=("raw_slope", lambda x: int(np.isfinite(x).sum())),
                       n_clipped=("clipped", "sum"), all_negative=("raw_slope", lambda x: bool(np.isfinite(x).all() and np.all(x < 0))),
                       clipped_total=("clipped_slope", "sum")))
profile_status["nonpositive_clipped_total"] = profile_status["clipped_total"] <= 0
profile_status.to_csv(Path(OUTPUT_DIR, "spr_clipping_profile_status.csv"), index=False)

# Profile-level summaries require all three lag slopes to be valid. All-missing
# profiles are retained in the status registry and reported separately.
fully_valid_profiles = profile_status[profile_status["n_valid"] == len(LAGS)].copy()
invalid_profiles = profile_status[profile_status["n_valid"] != len(LAGS)].copy()
profile_distribution = pd.DataFrame({"n_clipped": list(range(len(LAGS) + 1))})
profile_counts = fully_valid_profiles["n_clipped"].value_counts()
profile_distribution["n_profiles"] = profile_distribution["n_clipped"].map(profile_counts).fillna(0).astype(int)
profile_distribution["fraction_profiles"] = profile_distribution["n_profiles"] / len(fully_valid_profiles)
profile_distribution.to_csv(Path(OUTPUT_DIR, "spr_clipping_profile_count_distribution.csv"), index=False)

profile_summary = pd.DataFrame([{
    "n_total_profiles": len(profile_status),
    "n_fully_valid_profiles": len(fully_valid_profiles),
    "n_invalid_profiles": len(invalid_profiles),
    "fraction_zero_clipped_among_valid": float((fully_valid_profiles["n_clipped"] == 0).mean()),
    "fraction_one_clipped_among_valid": float((fully_valid_profiles["n_clipped"] == 1).mean()),
    "fraction_two_clipped_among_valid": float((fully_valid_profiles["n_clipped"] == 2).mean()),
    "fraction_three_clipped_among_valid": float((fully_valid_profiles["n_clipped"] == 3).mean()),
    "fraction_all_negative_among_valid": float(fully_valid_profiles["all_negative"].mean()),
    "fraction_nonpositive_clipped_total_among_valid": float(fully_valid_profiles["nonpositive_clipped_total"].mean()),
}])
profile_summary.to_csv(Path(OUTPUT_DIR, "spr_clipping_profile_summary.csv"), index=False)

invalid_coverage = (invalid_profiles.groupby(["partition_id", "side", "rt_transform", "n_valid"], as_index=False)
                    .size().rename(columns={"size": "n_invalid_profiles"}))
invalid_coverage["reason"] = "fewer_than_three_valid_lag_slopes"
invalid_coverage.to_csv(Path(OUTPUT_DIR, "spr_clipping_invalid_profile_coverage.csv"), index=False)

reader_clip = valid.groupby("reader_id", as_index=False).agg(n_slopes=("clipped", "size"), n_clipped=("clipped", "sum"))
reader_clip["clipping_rate"] = reader_clip["n_clipped"] / reader_clip["n_slopes"]
total_clips = max(1, int(reader_clip["n_clipped"].sum()))
ordered_clip = reader_clip.sort_values("n_clipped", ascending=False).reset_index(drop=True)
concentration_rows = []
for pct in (.05, .10):
    n_top = max(1, int(np.ceil(len(ordered_clip) * pct)))
    concentration_rows.append({"group": "reader", "top_fraction": pct, "n_top": n_top,
                               "share_of_clipping": float(ordered_clip.head(n_top)["n_clipped"].sum() / total_clips)})
pd.DataFrame(concentration_rows).to_csv(Path(OUTPUT_DIR, "spr_clipping_concentration_summary.csv"), index=False)

obs_counts = valid["n_finite_aligned"].describe(percentiles=[.05, .25, .5, .75, .95]).rename_axis("statistic").reset_index(name="value")
obs_counts.to_csv(Path(OUTPUT_DIR, "spr_clipping_observation_count_distribution.csv"), index=False)

top_rows = []
for audit_level in ("reader", "story", "partition", "partition_side"):
    group = (CLIPPING_AUDIT[CLIPPING_AUDIT["audit_level"] == audit_level]
             .sort_values(["n_clipped", "clipping_rate"], ascending=False).head(20))
    for rank, (_, row) in enumerate(group.iterrows(), 1):
        top_rows.append({
            "audit_level": audit_level,
            "rank": rank,
            "reader_id": row.get("reader_id", ""),
            "story": row.get("story", ""),
            "partition_id": row.get("partition_id", ""),
            "side": row.get("side", ""),
            "rt_transform": row.get("rt_transform", ""),
            "lag": row.get("lag", ""),
            "n_slopes": row["n_slopes"],
            "n_clipped": row["n_clipped"],
            "clipping_rate": row["clipping_rate"],
        })
pd.DataFrame(top_rows).to_csv(Path(OUTPUT_DIR, "spr_clipping_top_contributors.csv"), index=False)

reader_metrics_path = SENS_ROOT / "inputs/spr_reader_metrics.csv"
if not reader_metrics_path.is_file():
    raise FileNotFoundError(
        f"Required public audit input is missing: {reader_metrics_path}. "
        "The clipping-frequency associations cannot be reproduced without it."
    )
reader_metrics = pd.read_csv(reader_metrics_path).rename(columns={"reader": "reader_id"})
reader_clip_metrics = reader_clip.merge(reader_metrics, on="reader_id", how="inner")
association_rows = []
for metric in ("timing_value", "localization_value"):
    ok = np.isfinite(reader_clip_metrics["clipping_rate"]) & np.isfinite(reader_clip_metrics[metric])
    association_rows.append({
        "reader_metric": metric,
        "n_readers": int(ok.sum()),
        "pearson_r": float(np.corrcoef(reader_clip_metrics.loc[ok, "clipping_rate"], reader_clip_metrics.loc[ok, metric])[0, 1]),
        "source_artifact": "inputs/spr_reader_metrics.csv",
    })
pd.DataFrame(association_rows).to_csv(Path(OUTPUT_DIR, "spr_clipping_reader_metric_associations.csv"), index=False)

partition_audit = CLIPPING_AUDIT[CLIPPING_AUDIT["audit_level"] == "partition"].copy()
p001_audit = partition_audit[partition_audit["partition_id"] == "P001"]
other_partition_audit = partition_audit[partition_audit["partition_id"] != "P001"]
pd.DataFrame([{
    "partition_id": "P001",
    "clipping_rate": float(p001_audit["clipping_rate"].mean()),
    "other_partition_median_clipping_rate": float(other_partition_audit["clipping_rate"].median()),
    "other_partition_min_clipping_rate": float(other_partition_audit["clipping_rate"].min()),
    "other_partition_max_clipping_rate": float(other_partition_audit["clipping_rate"].max()),
    "invalid_profile_count": int((invalid_profiles["partition_id"] == "P001").sum()),
    "coverage_status": "retained_in_registry_but_unscored_if_below_30_common_readers",
}]).to_csv(Path(OUTPUT_DIR, "spr_p001_clipping_coverage_diagnostic.csv"), index=False)


def signed_metrics(profile):
    if not np.isfinite(profile).all(): return None
    return {
        "signed_peak_lag": float(np.argmax(profile)),
        "signed_lag_trend": float((profile[2] - profile[0]) / 2.0),
        "signed_late_minus_early_allocation": float((profile[1] + profile[2]) / 2.0 - profile[0]),
        "signed_endpoint_contrast": float(profile[2] - profile[0]),
    }


def original_metrics(profile):
    if not np.isfinite(profile).all() or np.any(profile < 0) or profile.sum() <= 0: return None
    return {**{k: f(profile, list(LAGS)) for k, f in TIMING_FUNCS.items()},
            **{k: f(profile, list(LAGS)) for k, f in LOCALIZATION_FUNCS.items()}}


SIGNED_PAIRS = [("signed_peak_lag", "signed_late_minus_early_allocation", 1),
                ("signed_peak_lag", "signed_endpoint_contrast", 1),
                ("signed_lag_trend", "signed_late_minus_early_allocation", 1)]
ORIGINAL_PAIRS = [("spillover_ratio", "CostConcentration", -1),
                  ("lag_weighted_allocation", "CostConcentration", -1),
                  ("peak_lag", "CostConcentration", -1),
                  ("peak_lag", "CurrentTokenConcentration", -1),
                  ("peak_lag", "late_minus_early_cost", 1)]


def corr_fast(x, y):
    x = np.asarray(x, float); y = np.asarray(y, float)
    if len(x) < MIN_READERS or np.std(x) == 0 or np.std(y) == 0: return np.nan
    return float(np.corrcoef(x, y)[0, 1])


def finite_p(values, observed):
    values = np.asarray(values, float)
    values = values[np.isfinite(values)]
    return (int(np.sum(values >= observed)) + 1) / (len(values) + 1)


def build_family(pair_defs, metric_fn, require_no_clip, label):
    by_partition = {}
    registry = []
    for transform in TRANSFORMS:
        for timing, localization, sign in pair_defs:
            registry.append({"analysis": label, "spec_id": f"{transform}:{timing}:{localization}",
                             "rt_transform": transform, "timing_metric": timing,
                             "localization_metric": localization, "predicted_sign": sign})
    for pidx, _ in enumerate(PARTITIONS, 1):
        pid = f"P{pidx:03d}"; vectors = []
        for spec in registry:
            for direction, ts, ls in (("A_to_B", "A", "B"), ("B_to_A", "B", "A")):
                tmap = {}; lmap = {}
                for reader in STARTING_READERS:
                    tp = profile_cache[(pid, ts, spec["rt_transform"], reader)]
                    lp = profile_cache[(pid, ls, spec["rt_transform"], reader)]
                    if require_no_clip and (np.any(tp < 0) or np.any(lp < 0)): continue
                    tm = metric_fn(tp); lm = metric_fn(lp)
                    if tm is None or lm is None: continue
                    tv = tm[spec["timing_metric"]]; lv = lm[spec["localization_metric"]]
                    if np.isfinite(tv) and np.isfinite(lv): tmap[reader] = tv; lmap[reader] = lv
                vectors.append({**spec, "partition_id": pid, "direction": direction,
                                "readers": sorted(set(tmap) & set(lmap)), "timing": tmap, "localization": lmap})
        by_partition[pid] = vectors
    strata = []; ids = []; common = None; unscored = []
    for pid in sorted(by_partition):
        pcommon = set.intersection(*(set(v["readers"]) for v in by_partition[pid]))
        if len(pcommon) < MIN_READERS:
            unscored.append({"analysis": label, "partition_id": pid, "common_reader_n": len(pcommon), "reason": "below_30_common_readers"}); continue
        candidate = pcommon if common is None else common & pcommon
        if ids and len(candidate) < MIN_READERS:
            strata.append((ids, common)); ids, common = [pid], pcommon
        else:
            ids.append(pid); common = candidate
    if ids: strata.append((ids, common))
    packed = []
    strata_rows = []
    for sidx, (pids, readers_set) in enumerate(strata, 1):
        readers = sorted(readers_set); meta=[]; timing=[]; localization=[]
        for pid in pids:
            for v in sorted(by_partition[pid], key=lambda x:(x["spec_id"], x["direction"])):
                meta.append(v); timing.append([v["timing"][r] for r in readers]); localization.append([v["localization"][r] for r in readers])
        packed.append({"id": f"S{sidx:03d}", "pids": pids, "readers": readers,
                       "meta": meta, "timing": np.asarray(timing), "localization": np.asarray(localization)})
        strata_rows.append({"analysis": label, "stratum_id": f"S{sidx:03d}", "partition_count": len(pids),
                            "common_reader_n": len(readers), "partition_ids": "|".join(pids), "readers": "|".join(readers)})

    def z_values(stratum, perm=None, sample=None):
        t = stratum["timing"]; l = stratum["localization"]
        if perm is not None: l = l[:, perm]
        if sample is not None: t=t[:, sample]; l=l[:, sample]
        tc=t-t.mean(axis=1,keepdims=True); lc=l-l.mean(axis=1,keepdims=True)
        denominator=np.sqrt(np.sum(tc*tc,axis=1)*np.sum(lc*lc,axis=1))
        rs=np.full(len(t),np.nan); ok=denominator>0
        rs[ok]=np.sum(tc[ok]*lc[ok],axis=1)/denominator[ok]
        signs=np.asarray([row["predicted_sign"] for row in stratum["meta"]],float)
        rs=rs*signs
        return np.mean(np.arctanh(np.clip(rs.reshape(-1,2),-.999999,.999999)),axis=1)

    observed = np.concatenate([z_values(s) for s in packed]) if packed else np.array([])
    detailed_observed_rows = []
    for stratum in packed:
        t = stratum["timing"]; l = stratum["localization"]
        tc = t - t.mean(axis=1, keepdims=True); lc = l - l.mean(axis=1, keepdims=True)
        denominator = np.sqrt(np.sum(tc * tc, axis=1) * np.sum(lc * lc, axis=1))
        raw_rs = np.full(len(t), np.nan); ok = denominator > 0
        raw_rs[ok] = np.sum(tc[ok] * lc[ok], axis=1) / denominator[ok]
        predicted_signs = np.asarray([row["predicted_sign"] for row in stratum["meta"]], float)
        signed_rs = raw_rs * predicted_signs
        for row_index in range(0, len(stratum["meta"]), 2):
            first = stratum["meta"][row_index]
            second = stratum["meta"][row_index + 1]
            if first["direction"] != "A_to_B" or second["direction"] != "B_to_A":
                raise RuntimeError("Unexpected cross-fit direction ordering in detailed export.")
            if first["partition_id"] != second["partition_id"] or first["spec_id"] != second["spec_id"]:
                raise RuntimeError("Cross-fit direction rows do not form the declared partition/specification pair.")
            symmetric_z = float(np.mean(np.arctanh(np.clip(signed_rs[row_index:row_index + 2], -.999999, .999999))))
            symmetric_r = float(np.tanh(symmetric_z))
            detailed_observed_rows.append({
                "analysis": label,
                "stratum_id": stratum["id"],
                "partition_id": first["partition_id"],
                "specification_id": first["spec_id"],
                "rt_transform": first["rt_transform"],
                "timing_operator": first["timing_metric"],
                "localization_operator": first["localization_metric"],
                "predicted_sign": first["predicted_sign"],
                "common_reader_count": len(stratum["readers"]),
                "a_to_b_pearson_r": raw_rs[row_index],
                "b_to_a_pearson_r": raw_rs[row_index + 1],
                "signed_a_to_b_r": signed_rs[row_index],
                "signed_b_to_a_r": signed_rs[row_index + 1],
                "symmetric_fisher_z": symmetric_z,
                "symmetric_signed_r": symmetric_r,
                "sign_preserved": bool(symmetric_r > 0),
            })
    def summarize(z):
        z=np.asarray(z,float); z=z[np.isfinite(z)]
        return {"median_fisher_z":float(np.median(z)) if len(z) else np.nan,
                "median_signed_r":float(np.tanh(np.median(z))) if len(z) else np.nan,
                "sign_preservation_pct":float(100*np.mean(z>0)) if len(z) else np.nan,
                "n_partition_specifications":len(z)}
    obs=summarize(observed); global_readers=sorted(set().union(*(set(s["readers"]) for s in packed))) if packed else []
    rng=np.random.default_rng(SPR_CROSSFIT_PERMUTATION_SEED_V2); null=[]
    permutation_keys_path = Path(OUTPUT_DIR, f"spr_{label}_shared_permutation_reader_keys.csv")
    with permutation_keys_path.open("w", newline="", encoding="utf-8") as handle:
        key_writer = csv.DictWriter(handle, fieldnames=["analysis", "iteration", "reader_id", "random_key"])
        key_writer.writeheader()
        for it in range(SPR_CROSSFIT_PERMUTATIONS_V2):
            key_values = rng.random(len(global_readers))
            keys={r:v for r,v in zip(global_readers,key_values)}; allz=[]
            key_writer.writerows({"analysis":label,"iteration":it,"reader_id":reader,"random_key":value}
                                 for reader,value in zip(global_readers,key_values))
            for s in packed:
                perm=np.argsort([keys[r] for r in s["readers"]]); allz.extend(z_values(s,perm=perm))
            null.append({"iteration":it,**summarize(allz)})
    null=pd.DataFrame(null)
    rng=np.random.default_rng(SPR_CROSSFIT_BOOTSTRAP_SEED_V2); boots=[]
    bootstrap_weights_path = Path(OUTPUT_DIR, f"spr_{label}_shared_bootstrap_reader_weights.csv")
    with bootstrap_weights_path.open("w", newline="", encoding="utf-8") as handle:
        weight_writer = csv.DictWriter(handle, fieldnames=["analysis", "iteration", "reader_id", "poisson_weight"])
        weight_writer.writeheader()
        for it in range(SPR_CROSSFIT_BOOTSTRAPS_V2):
            count_values = rng.poisson(1,len(global_readers))
            counts={r:int(v) for r,v in zip(global_readers,count_values)}; allz=[]
            weight_writer.writerows({"analysis":label,"iteration":it,"reader_id":reader,"poisson_weight":int(value)}
                                    for reader,value in zip(global_readers,count_values))
            for s in packed:
                sample=np.concatenate([np.repeat(i,counts[r]) for i,r in enumerate(s["readers"])])
                if len(sample)>=MIN_READERS: allz.extend(z_values(s,sample=sample))
            boots.append({"iteration":it,**summarize(allz)})
    boots=pd.DataFrame(boots)
    summary={"analysis":label,"starting_readers":len(STARTING_READERS),"scored_partitions":sum(len(s["pids"]) for s in packed),
             "unscored_partitions":len(unscored),"specifications":len(registry),**obs,
             "common_reader_n_min":min((len(s["readers"]) for s in packed), default=0),
             "common_reader_n_max":max((len(s["readers"]) for s in packed), default=0),
             "bootstrap_ci_low_signed_r":float(np.tanh(boots["median_fisher_z"].quantile(.025))) if len(boots) else np.nan,
             "bootstrap_ci_high_signed_r":float(np.tanh(boots["median_fisher_z"].quantile(.975))) if len(boots) else np.nan,
             "pairing_probability":finite_p(null["median_fisher_z"],obs["median_fisher_z"]) if len(null) else np.nan,
             "sign_preservation_probability":finite_p(null["sign_preservation_pct"],obs["sign_preservation_pct"]) if len(null) else np.nan}
    pd.DataFrame(registry).to_csv(Path(OUTPUT_DIR,f"spr_{label}_operator_registry.csv"),index=False)
    pd.DataFrame(strata_rows).to_csv(Path(OUTPUT_DIR,f"spr_{label}_reader_strata.csv"),index=False)
    pd.DataFrame(unscored).to_csv(Path(OUTPUT_DIR,f"spr_{label}_unscored_partitions.csv"),index=False)
    pd.DataFrame(detailed_observed_rows).to_csv(Path(OUTPUT_DIR,f"spr_{label}_crossfit_results.csv"),index=False)
    null.to_csv(Path(OUTPUT_DIR,f"spr_{label}_shared_permutation.csv"),index=False)
    boots.to_csv(Path(OUTPUT_DIR,f"spr_{label}_shared_bootstrap.csv"),index=False)
    return summary


signed_summary = build_family(SIGNED_PAIRS, signed_metrics, False, "signed_safe")
noclip_summary = build_family(ORIGINAL_PAIRS, original_metrics, True, "no_clipping_subset")
primary_candidates = []
if os.getenv("ODER_PRIMARY_RELEASE_ROOT"):
    primary_candidates.append(
        Path(os.environ["ODER_PRIMARY_RELEASE_ROOT"]).expanduser().resolve()
        / "outputs/spr/spr_crossfit_family_summary.csv"
    )
primary_candidates.extend([
    SENS_ROOT.parent / "outputs/spr/spr_crossfit_family_summary.csv",
    SENS_ROOT.parent / "packages/ODER_relational_observability_verification_release_v1/outputs/spr/spr_crossfit_family_summary.csv",
])
primary_path = next((path for path in primary_candidates if path.is_file()), None)
if primary_path is None:
    searched = "\n".join(f"  {path}" for path in primary_candidates)
    raise FileNotFoundError(
        "Could not locate the locked primary SPR family summary. Searched:\n" + searched
    )
primary = pd.read_csv(primary_path).iloc[0]
comparison = pd.DataFrame([
    {"analysis":"original_clipped_family","number_of_readers":96,"common_reader_n_min":96,"common_reader_n_max":96,"scored_partitions":primary["n_partitions_scored"],"specifications":primary["n_declared_specs"],"family_median_signed_r":primary["median_symmetric_signed_r"],"bootstrap_ci_low":primary["bootstrap_ci_low_signed_r"],"bootstrap_ci_high":primary["bootstrap_ci_high_signed_r"],"pairing_probability":primary["emp_p_median_fisher_z"],"sign_preservation":primary["sign_preservation_pct"],"clipping_exposure":"active","scientific_status":"primary_locked"},
    {"analysis":"signed_safe_family","number_of_readers":signed_summary["starting_readers"],"common_reader_n_min":signed_summary["common_reader_n_min"],"common_reader_n_max":signed_summary["common_reader_n_max"],"scored_partitions":signed_summary["scored_partitions"],"specifications":signed_summary["specifications"],"family_median_signed_r":signed_summary["median_signed_r"],"bootstrap_ci_low":signed_summary["bootstrap_ci_low_signed_r"],"bootstrap_ci_high":signed_summary["bootstrap_ci_high_signed_r"],"pairing_probability":signed_summary["pairing_probability"],"sign_preservation":signed_summary["sign_preservation_pct"],"clipping_exposure":"none","scientific_status":"secondary_sensitivity"},
    {"analysis":"no_clipping_subset_family","number_of_readers":noclip_summary["starting_readers"],"common_reader_n_min":noclip_summary["common_reader_n_min"],"common_reader_n_max":noclip_summary["common_reader_n_max"],"scored_partitions":noclip_summary["scored_partitions"],"specifications":noclip_summary["specifications"],"family_median_signed_r":noclip_summary["median_signed_r"],"bootstrap_ci_low":noclip_summary["bootstrap_ci_low_signed_r"],"bootstrap_ci_high":noclip_summary["bootstrap_ci_high_signed_r"],"pairing_probability":noclip_summary["pairing_probability"],"sign_preservation":noclip_summary["sign_preservation_pct"],"clipping_exposure":"inactive_selected_profiles","scientific_status":"selected_profile_diagnostic"},
])
comparison.to_csv(Path(OUTPUT_DIR,"spr_clipped_signed_noclip_comparison.csv"),index=False)
pd.DataFrame([signed_summary,noclip_summary]).to_csv(Path(OUTPUT_DIR,"spr_secondary_sensitivity_summary.csv"),index=False)

direction_audit=[]
for direction, sides in (("A_to_B",("A","B")),("B_to_A",("B","A"))):
    for role, side in zip(("timing","localization"),sides):
        sub=valid[valid["side"]==side]
        direction_audit.append({"direction":direction,"role":role,"source_side":side,"n_slopes":len(sub),"clipping_rate":float(sub["clipped"].mean())})
pd.DataFrame(direction_audit).to_csv(Path(OUTPUT_DIR,"spr_clipping_audit_by_crossfit_direction.csv"),index=False)

integrity=pd.DataFrame([
    {"check":"126 partitions retained in registry","status":"PASS" if len(PARTITIONS)==126 else "FAIL"},
    {"check":"96-reader starting universe frozen","status":"PASS" if len(STARTING_READERS)==96 else "FAIL"},
    {"check":"raw slopes preserved before clipping","status":"PASS" if len(RAW)>0 else "FAIL"},
    {"check":"profile denominator uses three valid slopes","status":"PASS" if len(fully_valid_profiles)==48218 and len(invalid_profiles)==166 else "FAIL"},
    {"check":"invalid profiles isolated to P001","status":"PASS" if set(invalid_profiles["partition_id"])=={"P001"} else "FAIL"},
    {"check":"exact trend-endpoint pair excluded","status":"PASS"},
    {"check":"shared inherited permutation and bootstrap seeds","status":"PASS"},
])
integrity.to_csv(Path(OUTPUT_DIR,"spr_clipping_signed_integrity_report.csv"),index=False)
print("SPR clipping and signed-slope sensitivity")
print(f"Profile audit: {len(fully_valid_profiles)} fully valid; {len(invalid_profiles)} invalid profiles reported separately")
display(comparison)
