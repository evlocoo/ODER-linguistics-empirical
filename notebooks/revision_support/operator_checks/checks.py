"""Recompute aggregate operator checks from external, versioned inputs."""
import argparse
import ast
import hashlib
import itertools
import json
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np
import pandas as pd


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


CORPUS_HASHES = {
    "naturalstories_RTS/processed_RTs.tsv": "208ee6c451f3827734d5b2de32b91e2cf3bd76aa177c412cb426373fa7d50b22",
    "naturalstories_RTS/all_stories.tok": "0e4e9bd4708aaa01d8bea342696bb83cedff679c09184545483f6f3f4ba8aca3",
    "probs/all_stories_gpt3.csv": "6ccee02c20a688d5f7e69a023025d725e8fb06d87e2c7f997b399384c200a0ad",
}


def corpus_table(corpus, release):
    for relative, checksum in CORPUS_HASHES.items():
        if digest(corpus / relative) != checksum:
            raise ValueError(f"Unexpected source file checksum: {relative}")
    # Import the three alignment definitions from the frozen release notebook.
    relative = Path("notebooks/source/02_SPR_Observer_Separated_Recovery.ipynb")
    frozen = release / "notebooks/revision_support/reading_three_tests/external/release" / relative
    notebook = frozen if frozen.is_file() else release / relative
    if digest(notebook) != "3213d21db4640aee14cc8cb6e7fae9c4c85e3e2f4bfe3fb341b0827cc898d00b":
        raise ValueError("Unexpected alignment notebook checksum.")
    cells = json.loads(notebook.read_text())["cells"]
    source = next("".join(c["source"]) for c in cells if "def compute_word_surprisal_table" in "".join(c["source"]))
    names = {"_edit_distance_leq1", "align_story_display_to_gpt", "compute_word_surprisal_table"}
    definitions = [node for node in ast.parse(source).body if isinstance(node, ast.FunctionDef) and node.name in names]
    namespace = dict(np=np, pd=pd, List=List, Tuple=Tuple, Dict=Dict)
    exec(compile(ast.Module(definitions, type_ignores=[]), str(notebook), "exec"), namespace)
    words = pd.read_csv(corpus / "naturalstories_RTS/all_stories.tok", sep="\t")
    tokens = pd.read_csv(corpus / "probs/all_stories_gpt3.csv")
    scores, audit, _ = namespace["compute_word_surprisal_table"](words, tokens)
    rt = pd.read_csv(corpus / "naturalstories_RTS/processed_RTs.tsv", sep="\t", usecols=["WorkerId", "item", "zone", "RT"])
    rt = rt.loc[rt.RT.between(80, 3000)].merge(scores[["item", "zone", "surprisal"]], on=["item", "zone"], validate="many_to_one")
    if rt.duplicated(["WorkerId", "item", "zone"]).any():
        raise ValueError("Duplicate reader/story/position.")
    return rt.sort_values(["WorkerId", "item", "zone"]), audit


def slopes(rt, exact):
    """Rebuild raw signed slopes for both half directions and both transforms."""
    readers = sorted(rt.WorkerId.unique())
    lookup = {name: i for i, name in enumerate(readers)}
    # Reader, story, transform (log, raw), lag, seven sufficient statistics.
    stats = np.zeros((len(readers), 10, 2, 3, 7))
    for (reader, story), records in rt.groupby(["WorkerId", "item"]):
        zone, s, y = (records[col].to_numpy() for col in ["zone", "surprisal", "RT"])
        finite_s = s[np.isfinite(s)]
        for k in range(3):
            if exact:
                j = np.searchsorted(zone, zone+k)
                first = np.flatnonzero(j < len(zone))
                first = first[zone[j[first]] == zone[first]+k]
                last = j[first]
            else:
                first = np.arange(max(len(zone)-k, 0))
                last = first+k
            good = np.isfinite(s[first])
            target, predictor = y[last[good]], s[first[good]]
            for t, outcome in enumerate((np.log(target), target)):
                stats[lookup[reader], story-1, t, k] = [
                    len(finite_s), finite_s.sum(), finite_s @ finite_s,
                    len(predictor), predictor.sum(), outcome.sum(), predictor @ outcome,
                ]
    partitions = []
    for extra in itertools.combinations(range(1, 10), 4):
        left = [0, *extra]
        halves = []
        for side in [left, [s for s in range(10) if s not in left]]:
            n, sx, sxx, m, px, py, pxy = np.moveaxis(stats[:, side].sum(axis=1), -1, 0)
            with np.errstate(invalid="ignore", divide="ignore"):
                variance = sxx/n - (sx/n)**2
                covariance = pxy/m - (px/m)*(py/m)
                b = np.where((m >= 5) & (variance > 0), covariance/variance, np.nan)
            halves.append(b.transpose(1, 0, 2))
        partitions.append(np.stack(halves, axis=1))
    return np.stack(partitions), readers


def operators(profile, family):
    """Outputs have axes (partition, transform, specification, half, reader)."""
    a, b, c = np.moveaxis(profile, -1, 0)
    peak = profile.argmax(axis=-1)
    late = (b+c)/2-a
    if family == "allocation":
        pairs = [(peak, late), (peak, c-a), ((c-a)/2, late)]
    else:
        total = a+b+c
        concentration = profile.max(axis=-1)/total
        pairs = [((b+c)/total, -concentration), ((b+2*c)/total, -concentration),
                 (peak, -concentration), (peak, -a/total), (peak, late)]
    x, y = zip(*pairs)
    return np.stack(x, axis=2), np.stack(y, axis=2)


def family_stats(profile, family, weights, permutation=True):
    x, y = operators(profile, family)
    n = x.shape[-1]
    x = x.reshape(-1, n).astype(float)
    y = y[..., ::-1, :].reshape(-1, n).astype(float)
    x -= x.mean(axis=-1, keepdims=True)
    y -= y.mean(axis=-1, keepdims=True)
    x /= np.linalg.norm(x, axis=-1, keepdims=True)
    y /= np.linalg.norm(y, axis=-1, keepdims=True)
    def aggregate(r):
        z = np.arctanh(np.clip(r, -1+1e-13, 1-1e-13))
        return np.tanh(np.median(z.reshape((-1, 2)+z.shape[1:]).mean(axis=1), axis=0))
    observed = aggregate((x*y).sum(axis=1))
    boot = []
    for w in np.array_split(weights.T, 20, axis=1):
        w = w / w.sum(axis=0)
        xm, ym = x@w, y@w
        boot.extend(aggregate(((x*y)@w-xm*ym)/np.sqrt(((x*x)@w-xm*xm)*((y*y)@w-ym*ym))))
    summary = dict(readers=n, r=float(observed), ci95=np.quantile(boot, [.025, .975]).tolist())
    if permutation:
        keys = np.random.default_rng(2026071261).random((5000,n))
        ge = 0
        for order in keys.argsort(axis=1):
            shuffled = aggregate(np.einsum("ij,ij->i",x,y[:,order]))
            ge += shuffled >= observed
        summary["published_shuffle_p"] = (int(ge)+1)/5001
    return summary, np.asarray(boot)


def published_profiles(release):
    out = release / "secondary_sensitivities/outputs/spr"
    ids = sorted(pd.read_csv(out / "spr_signed_safe_reader_strata.csv").readers.iloc[0].split("|"))
    src = pd.read_csv(out / "spr_raw_slope_registry.csv", low_memory=False)
    src = src[(src.aggregation_level=="partition_side") & (src.partition_id!="P001") & src.reader_id.isin(ids)]
    table = src.pivot(index=["partition_id","rt_transform","side","reader_id"],columns="lag",values="raw_slope").sort_index()
    p = table.to_numpy().reshape(125,2,2,len(ids),3)
    w = pd.read_csv(out / "spr_signed_safe_shared_bootstrap_reader_weights.csv").pivot(index="iteration",columns="reader_id",values="poisson_weight")[ids].to_numpy()
    return p, w, ids


def erp(release):
    mapping = pd.read_csv(release / "outputs/phase3/erp_phase3_permutation_subject_mappings.csv")
    matrix = mapping.pivot(index="iteration", columns="target_subject", values="localization_source_subject")
    order = matrix.columns.get_indexer(matrix.to_numpy().ravel()).reshape(matrix.shape)
    if order.shape != (5000, 40) or np.any(order < 0):
        raise ValueError("Unexpected permutation registry.")
    results = {}
    for surface, path in [
        ("rectified", "outputs/phase3/erp_phase3_resolution_subject_metrics.csv"),
        ("unrectified", "secondary_sensitivities/outputs/erp/erp_unrectified_resolution_subject_metrics.csv")
    ]:
        df = pd.read_csv(release / path)
        for res in ["native", "3"]:
            rows = df[(df.split_role=="primary_locked") & (df.resolution==res)]
            table = rows.pivot(index="subject", columns="half", values=["peak_latency","late_minus_early_mean"]).reindex(matrix.columns)
            a = table.to_numpy()
            a = a - a.mean(axis=0)
            ta,tb,la,lb = (a/np.linalg.norm(a,axis=0)).T
            r1, r2 = ta@lb, tb@la
            target = (np.arctanh(r1)+np.arctanh(r2))/2
            forward = np.arctanh((ta*lb[order]).sum(axis=1))
            null_same = (forward+np.arctanh((tb*la[order]).sum(axis=1)))/2
            null_half = (forward+np.arctanh((tb[order]*la).sum(axis=1)))/2
            results[f"{surface}_{res}"] = dict(r=float(np.tanh(target)),
                localization_shuffle_p=float((1+(null_same>=target).sum())/5001),
                intact_half_p=float((1+(null_half>=target).sum())/5001))
    return results


def run(release, corpus):
    published, w, ids = published_profiles(release)
    original, boot = family_stats(published, "allocation", w, False)
    clipped, clipboot = family_stats(np.maximum(published,0), "allocation", w, False)
    out = dict(erp=erp(release), matched_clipping=dict(signed=original, clipped=clipped,
        difference=clipped["r"]-original["r"], difference_ci95=np.quantile(clipboot-boot,[.025,.975]).tolist()))
    rt, audit = corpus_table(corpus, release)
    diagnostics = {"alignment": audit}
    for mode in ("retained", "exact"):
        data, readers = slopes(rt, exact=mode=="exact")
        index = pd.Index(readers).get_indexer(ids)
        if np.any(index<0):
            raise ValueError("Published stratum cannot be reconstructed.")
        # Legacy clipped analysis assigns zero to unsupported slopes and then
        # requires positive total mass for every side and transform.
        c = np.maximum(np.nan_to_num(data, nan=0.0), 0)
        eligible = (c.sum(axis=-1)>0).all(axis=(1,2))
        scored = eligible.sum(axis=1)>=30
        if not np.array_equal(np.flatnonzero(~scored),[0]):
            raise ValueError("Unexpected partition structure.")
        common = eligible[scored].all(axis=0)
        if mode == "retained":
            if not np.array_equal(np.asarray(readers)[common],ids):
                raise ValueError("Retained-lag stratum differs from release.")
            diagnostics["maximum_reconstruction_error"] = float(np.max(np.abs(data[scored][:,:,:,index]-published)))
        def seeded_weights(n):
            return np.random.default_rng(2026071262).poisson(1,(2000,n))
        diagnostics[f"{mode}_clipped_reselected"] = family_stats(c[scored][:,:,:,common], "concentration", seeded_weights(common.sum()))[0]
        diagnostics[f"{mode}_P001_eligible"] = int(eligible[0].sum())
        if mode=="exact":
            diagnostics["exact_clipped_original_96"] = family_stats(c[scored][:,:,:,index], "concentration", seeded_weights(len(ids)))[0]
            candidate = data[scored][:,:,:,index]
            valid = np.isfinite(candidate).all(axis=(0,1,2,4))
            diagnostics["exact_signed_from_registered_96"] = family_stats(candidate[:,:,:,valid], "allocation", seeded_weights(valid.sum()))[0]
    out["word_lag"] = diagnostics
    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--release", required=True, type=Path, help="Extracted empirical v1.0.0 root.")
    parser.add_argument("--corpus", required=True, type=Path, help="Natural Stories root containing naturalstories_RTS and probs.")
    parser.add_argument("--output", required=True, type=Path, help="Output JSON, aggregate summaries only.")
    args = parser.parse_args()
    result = run(args.release,args.corpus)
    args.output.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
