"""UCL lexical and positional block analysis under the accompanying frozen protocol."""
import argparse
import csv
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd


def construct(raw, predictors):
    from profiles import _stimulus_features, _aligned_indices, CONTRASTS, build_profiles
    from run import split_sentences

    keys = ["sent_nr", "word_pos", "word"]
    records = pd.read_csv(raw / "selfpacedreading.RT.txt", sep="\t", quoting=csv.QUOTE_NONE,
                          keep_default_na=False, usecols=["subj_nr", *keys, "RT"])
    records["RT"] = pd.to_numeric(records.RT, errors="coerce")
    ids, assignments = split_sentences(records)
    metadata = pd.read_csv(raw / "selfpacedreading.subj.txt", sep="\t")
    readers = np.sort(metadata.loc[(metadata.age_en == 0) & (metadata.correct >= .8), "subj_nr"])
    words = records[keys].drop_duplicates()
    pred = pd.read_csv(predictors / "predictors.tsv", sep="\t", keep_default_na=False)
    full = records.merge(pred[keys + ["surprisal"]], how="left", on=keys, validate="many_to_one")
    assert len(full) == len(records) and np.isfinite(full.surprisal).all()
    exact, counts = build_profiles(full, assignments, ids, readers, mode="exact", transform="log",
                                   stimuli=words)
    f = (full[full.subj_nr.isin(readers) & full.RT.gt(100) & full.RT.lt(3000)]
         .merge(_stimulus_features(words), on=keys[:2], validate="many_to_one")
         .sort_values(["subj_nr", "sent_nr", "word_pos"]))
    n, m = len(readers), len(ids)
    group = np.searchsorted(readers, f.subj_nr) * m + np.searchsorted(ids, f.sent_nr)
    sel = np.stack([assignments == 0, assignments == 1], axis=1).reshape(-1, m)
    def pool(g, *fields):
        arr = np.stack([np.bincount(g, weights=x, minlength=n * m) for x in fields], axis=-1)
        arr = arr.reshape(n, m, -1).transpose(1, 0, 2)
        return (sel @ arr.reshape(m, -1)).reshape(len(assignments), 2, n, -1)

    s = f.surprisal.to_numpy()
    log_rt = np.log(f.RT.to_numpy())
    pos = f.word_pos.to_numpy()
    length, frequency, relative, final = f[["length", "frequency", "relative", "final"]].to_numpy().T
    total, sx, sxx = np.moveaxis(pool(group, None, s, s*s), -1, 0)
    # The original estimator uses the half's source-token variance before selecting lag pairs.
    var = sxx / total - (sx / total)**2
    by_block = {k: [] for k in ("lexical", "position", "aligned", "exact")}
    for lag in range(3):
        a, b = _aligned_indices(group, pos, lag, True)
        x, y = s[a], log_rt[b]
        z = np.column_stack((np.ones(len(x)), length[a], length[b], frequency[a], frequency[b],
                             relative[a], relative[b], final[b]))
        i, j = np.triu_indices(z.shape[1])
        fields = [z[:,u] * z[:,v] for u,v in zip(i,j)]
        fields += [x * col for col in z.T] + [y * col for col in z.T] + [x*y]
        sums = pool(group[a], *fields)
        gram = np.empty((*sums.shape[:-1], 8, 8))
        gram[...,i,j] = gram[...,j,i] = sums[...,:len(i)]
        zx = sums[...,len(i):len(i)+8]
        zy = sums[...,len(i)+8:len(i)+16]
        count = gram[...,0,0]
        np.testing.assert_array_equal(count, counts[...,lag])
        intercept = zx[...,0] * zy[...,0] / count
        denom = count * var
        for name, cols in (("lexical",[0,1,2,3,4]), ("position",[0,5,6,7]),
                           ("aligned",list(range(8)))):
            block = gram[...,cols,:][...,:,cols]
            coef = (np.linalg.pinv(block, hermitian=True, rcond=1e-12) @ zx[...,cols,None])[...,0]
            aligned = (np.sum(coef * zy[...,cols], axis=-1) - intercept) / denom
            by_block[name].append(aligned)
        by_block["exact"].append((sums[...,-1] - intercept) / denom)
    p = {k: np.stack(v, axis=-1) @ CONTRASTS.T for k,v in by_block.items()}
    p["residual"] = p["exact"] - p["aligned"]
    p["lexical_after_position"] = p["aligned"] - p["position"]
    p["position_after_lexical"] = p["aligned"] - p["lexical"]
    p["shared"] = p["lexical"] + p["position"] - p["aligned"]
    def equal(x,y):
        np.testing.assert_allclose(x,y,rtol=1e-11,atol=1e-12)
    equal(p["exact"],exact)
    equal(p["residual"] + p["aligned"],exact)
    equal(p["lexical"] + p["position_after_lexical"],p["aligned"])
    equal(p["position"] + p["lexical_after_position"],p["aligned"])
    equal(p["lexical_after_position"] + p["position_after_lexical"] + p["shared"],p["aligned"])
    return p, {"readers":n,"sentence_count":m,"sentence_partitions":len(assignments),
               "observed_word_pairs_by_lag":counts[0].sum(axis=(0,1)).tolist()}


def common_gain(input_profile, target_profile, weights):
    """Two-coordinate OLS to a fixed target, pooling squared errors in both directions."""
    from models import fold_ids
    n = input_profile.shape[2]
    total_loss = np.zeros((len(weights),len(input_profile),2))
    for side in (0,1):
        x = input_profile[:,side].transpose(1,0,2)
        y = target_profile[:,1-side].transpose(1,0,2)
        values = np.concatenate((x,y),axis=-1)
        # One initial centering/scale is cancelled by later training-fold standardization.
        values = (values - values.mean(axis=0)) / values.std(axis=0)
        design = np.concatenate((np.ones_like(values[...,:1]),values),axis=-1)
        bank = (design[...,None] * design[...,None,:]).reshape(n,-1)
        for folds in fold_ids(n):
            for f in range(5):
                held = folds == f
                for start in range(0,len(weights),64):
                    sl = slice(start,start+64)
                    w = weights[sl]
                    train = (w[:,~held] @ bank[~held]).reshape(-1,len(input_profile),5,5)
                    test = (w[:,held] @ bank[held]).reshape(train.shape)
                    count = train[...,0,0]
                    assert (count > 0).all()
                    mu = train[...,0,1:] / count[...,None]
                    mu_outer = mu[...,None] * mu[...,None,:]
                    cov = train[...,1:,1:] / count[...,None,None] - mu_outer
                    sd = np.sqrt(np.diagonal(cov,axis1=-2,axis2=-1))
                    assert np.isfinite(sd).all() and (sd>0).all()
                    den = sd[...,None] * sd[...,None,:]
                    cov = cov / den
                    assert (np.linalg.det(cov[...,:2,:2])>1e-12).all()
                    coef = np.linalg.solve(cov[...,:2,:2],cov[...,:2,2:])
                    cross = mu[...,None] * test[...,None,0,1:]
                    scatter = (test[...,1:,1:] - cross - cross.swapaxes(-2,-1)
                               + test[...,0,0,None,None] * mu_outer) / den
                    base = np.trace(scatter[...,2:,2:],axis1=-2,axis2=-1)
                    full = (base - 2*np.sum(coef*scatter[...,:2,2:],axis=(-2,-1))
                            + np.sum(coef*(scatter[...,:2,:2]@coef),axis=(-2,-1)))
                    total_loss[sl,:,0] += full
                    total_loss[sl,:,1] += base
    assert np.isfinite(total_loss).all() and np.all(total_loss>0)
    return 1 - total_loss[...,0]/total_loss[...,1], total_loss[...,1]


def direct_gain(input_profile,target_profile):
    """Independent unweighted check using reader-level design matrices and least squares."""
    from models import fold_ids
    n = input_profile.shape[2]
    loss = np.zeros((len(input_profile),2))
    for i in range(len(input_profile)):
        for side in (0,1):
            x,y = input_profile[i,side],target_profile[i,1-side]
            for folds in fold_ids(n):
                for f in range(5):
                    held = folds == f
                    xm,ym = x[~held].mean(axis=0),y[~held].mean(axis=0)
                    xs,ys = x[~held].std(axis=0),y[~held].std(axis=0)
                    coef = np.linalg.lstsq((x[~held]-xm)/xs,(y[~held]-ym)/ys,rcond=None)[0]
                    truth = (y[held]-ym)/ys
                    loss[i] += [np.square(truth-((x[held]-xm)/xs)@coef).sum(),np.square(truth).sum()]
    return 1-loss[:,0]/loss[:,1]


def summary(values):
    return [float(values[0]),*map(float,np.quantile(values[1:],[.025,.975]))]


def execute(args):
    sys.path.insert(0, str(args.ucl.resolve()))
    from rank_ci import rank_gain_ci

    p,metadata = construct(args.raw_dir or args.ucl/'inputs',args.predictor_dir or args.ucl/'inputs')
    n = metadata["readers"]
    weights = np.vstack([np.ones(n),np.random.default_rng(20261121).multinomial(n,np.full(n,1/n),499)])
    result = {"sample":metadata,"units":"fraction; summaries are point, lower 95%, upper 95%",
              "uncertainty":"499 paired reader bootstrap refits, fixed sentence layouts and folds",
              "protocol_sha256":hashlib.sha256(Path(__file__).with_name("protocol.md").read_bytes()).hexdigest(),
              "own_target":{}, "common_target":{}}
    common = {}
    for name in ("lexical","position"):
        raw,denominator = common_gain(p[name],p["aligned"],weights)
        np.testing.assert_allclose(raw[0],direct_gain(p[name],p["aligned"]),rtol=1e-10,atol=1e-12)
        if name=="lexical":
            common_denominator = denominator
        else:
            np.testing.assert_allclose(denominator,common_denominator,rtol=1e-12)
        common[name]=np.median(raw,axis=1)
        result["common_target"][name]=summary(common[name])
    result["common_target"]["lexical_minus_position"]=summary(common["lexical"]-common["position"])
    fits = {}
    for name,profile in p.items():
        fit=rank_gain_ci(profile)["rank_one"]
        assert fit["invalid_draw_count"]==0
        fits[name]=np.r_[fit["point"],fit["draws"]]
        result["own_target"][name]=summary(fits[name])
    for a,b in (("lexical","position"),("lexical_after_position","position_after_lexical")):
        result["own_target"][f"{a}_minus_{b}"]=summary(fits[a]-fits[b])
    previous=json.loads(args.baseline.read_text())
    for new,original in (("exact","exact"),("aligned","aligned"),("residual","orthogonal")):
        np.testing.assert_allclose(result["own_target"][new],previous[original],rtol=1e-8,atol=1e-10)
    result["rms_slope_contrasts"]={name:np.sqrt(np.mean(profile**2,axis=(0,1,2))).tolist()
                                   for name,profile in p.items()}
    result["invalid_draws"]=0
    args.output.write_text(json.dumps(result,indent=2)+"\n")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ucl",type=Path,required=True,help="Released UCL code directory")
    parser.add_argument("--raw-dir",type=Path,help="Directory with original participant and raw reading files")
    parser.add_argument("--predictor-dir",type=Path,help="Directory with released predictors.tsv")
    parser.add_argument("--baseline",type=Path,required=True,help="Notebook 07 expected/adjust/paired.json")
    parser.add_argument("--output",type=Path,default=Path("results.json"))
    execute(parser.parse_args())
