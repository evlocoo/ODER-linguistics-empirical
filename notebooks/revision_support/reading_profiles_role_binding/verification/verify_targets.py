"""Independent row-level reconstruction from the original UCL response tables."""
import argparse
import csv
import json
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = "Semantic_Timing_Reproducibility_Notebooks/"
SUPPORT = ROOT + "notebooks/revision_support/ucl/"


def read_table(z, name, **kwargs):
    with z.open(name) as stream:
        return pd.read_csv(stream, **kwargs)


def load_ucl(archive):
    with zipfile.ZipFile(archive) as z:
        companion = "external/ucl/inputs/"
        if companion+"predictors.tsv" in z.namelist():
            raw_root = predictor_root = companion
        else:
            raw_root, predictor_root = ROOT+"inputs/ucl/", SUPPORT+"inputs/"
        rt = read_table(z, raw_root+"selfpacedreading.RT.txt",
                        sep="\t", quoting=csv.QUOTE_NONE, keep_default_na=False)
        meta = read_table(z, raw_root+"selfpacedreading.subj.txt", sep="\t")
        predictors = read_table(z, predictor_root+"predictors.tsv",
                                sep="\t", quoting=csv.QUOTE_NONE, keep_default_na=False)
    splits = pd.read_csv(Path(__file__).parent/"reference"/"sentence_splits.csv").set_index("sent_nr")
    # Archived primary_native_{retained,exact}_log / median_correlation, in
    # UCL transfer output/results.json of Semantic_Timing_Reproducibility_Notebooks.zip.
    published = {"retained":[.728918835856778,.6092649356610467],
                 "exact":[.7240816464685067,.6067499521046358]}
    readers = np.sort(meta.loc[(meta.age_en==0) & (meta.correct>=.8), "subj_nr"])
    tokens = predictors.copy()
    group = tokens.groupby("sent_nr").word_pos
    first, last = group.transform("min"), group.transform("max")
    tokens["relative"] = (tokens.word_pos-first)/(last-first).clip(lower=1)
    tokens["final"] = (tokens.word_pos==last).astype(float)
    tokens["length"] = tokens.word.str.len()
    # The archived lexical-form length excludes edge punctuation on 447 positions.
    assert (tokens.length != tokens.word_length).sum() == 447
    # Basis chosen from the corpus type-position inventory, without reader RTs.
    for col in ["length", "zipf_frequency", "surprisal", "relative"]:
        for i,knot in enumerate(tokens[col].quantile([1/3,2/3])):
            tokens[f"{col}_h{i}"] = (tokens[col]-knot).clip(lower=0)
    tokens["len_frequency"] = tokens.length*tokens.zipf_frequency
    tokens["frequency_surprisal"] = tokens.zipf_frequency*tokens.surprisal
    rt = rt[rt.subj_nr.isin(readers)].copy()
    rt["RT"] = pd.to_numeric(rt.RT, errors="coerce")
    rt = rt[(rt.RT > 100) & (rt.RT < 3000)]
    rt = rt.merge(tokens, on=["sent_nr","word_pos","word"], validate="many_to_one")
    rt["log_rt"] = np.log(rt.RT)
    assert rt.shape[0]==166594 and len(readers)==54 and len(tokens)==4957
    return readers,rt,splits,published


def pair_indices(rows, lag, mode):
    # Explicit relational self-join. Only eligible focal and response rows enter.
    work = rows[["sent_nr","word_pos"]].reset_index(drop=True).copy()
    if mode == "retained":
        work["offset"] = work.groupby("sent_nr").cumcount()
    else:
        work["offset"] = work.word_pos
    work["idx"] = np.arange(len(work))
    focal = work[["sent_nr","offset","idx"]].rename(columns={"idx":"focal"})
    focal["offset"] += lag
    links = focal.merge(work[["sent_nr","offset","idx"]], on=["sent_nr","offset"],
                        validate="one_to_one")
    return links.focal.to_numpy(),links.idx.to_numpy()


def profile(x, y, kept, pairs):
    # The denominator uses all eligible focal-word observations in the target half.
    # Only the covariance numerator is centered on the observed lag-specific pairs.
    var = x[kept].var()
    slopes = []
    for f,t in pairs:
        good = kept[f]
        assert np.array_equal(good, kept[t])
        xf = x[f[good]]
        yt = y[t[good]]
        slopes.append(np.mean((xf-xf.mean())*(yt-yt.mean()))/var)
    a,b,c = slopes
    return np.array([(c-a)/np.sqrt(2),(a-2*b+c)/np.sqrt(6)])


def design(rows, rich):
    base=["length","zipf_frequency","surprisal","relative"]
    cols=[*base,"final"]
    if rich:
        cols += [f"{v}_h{i}" for v in base for i in (0,1)]
        cols += ["len_frequency","frequency_surprisal"]
    return np.column_stack([np.ones(len(rows)), rows[cols].values])


def run(archive):
    readers,rt,splits,published = load_ucl(archive)
    observed={m:np.empty((16,2,len(readers),2)) for m in ["retained","exact"]}
    direct={m:np.empty((16,2,len(readers),2)) for m in ["linear","spline"]}
    for i,reader in enumerate(readers):
        rows=rt[rt.subj_nr==reader].sort_values(["sent_nr","word_pos"]).reset_index(drop=True)
        x, y = rows.surprisal.values, rows.log_rt.values
        assignments = splits.loc[rows.sent_nr].values
        pairs = {m:[pair_indices(rows,k,m) for k in range(3)] for m in observed}
        designs = {m:design(rows,m=="spline") for m in direct}
        for split in range(16):
            for half in (0,1):
                keep = assignments[:,split] == half
                for m in observed:
                    observed[m][split,half,i] = profile(x,y,keep,pairs[m])
                # The array indexes the TARGET half. All word model training is on the opposite half.
                for m,mat in designs.items():
                    coef = np.linalg.lstsq(mat[~keep],y[~keep],rcond=None)[0]
                    direct[m][split,half,i] = profile(x,mat@coef,keep,pairs["exact"])
    published_error={}
    for m,a in observed.items():
        coefficient=np.median([[np.corrcoef(p[0,:,i],p[1,:,i])[0,1] for i in (0,1)]
                               for p in a],axis=0)
        ref=published[m]
        np.testing.assert_allclose(coefficient,ref,rtol=0,atol=1e-10)
        published_error[m]=max(abs(coefficient-ref))
    return readers,observed,direct,published_error


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive",type=Path)
    parser.add_argument("out",type=Path,help="Independent working arrays for cross-check")
    args=parser.parse_args()
    readers,observed,direct,published_error=run(args.archive)
    np.savez_compressed(args.out, readers=readers, **observed,**direct)
    print(json.dumps({"readers":len(readers),"partitions":16,
                      "max_abs_error_in_archived_median_cross_half_correlations":published_error},
                     indent=2))
