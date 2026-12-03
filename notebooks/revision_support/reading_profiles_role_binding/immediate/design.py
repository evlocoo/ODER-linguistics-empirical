"""Build independently calibrated target profiles from the public UCL companion."""
import csv
import hashlib
from pathlib import Path
import sys
from zipfile import ZipFile
import numpy as np
import pandas as pd

KEY = ["sent_nr", "word_pos", "word"]
COMPANION = "external/ucl/"

def build_basis(words):
    groups = words.groupby("sent_nr").word_pos
    lo, hi = groups.transform("min"), groups.transform("max")
    length = words.word.str.len().to_numpy()
    zipf = words.zipf_frequency.to_numpy()
    surprise = words.surprisal.to_numpy()
    relative = ((words.word_pos - lo) / (hi - lo).clip(lower=1)).to_numpy()
    final = (words.word_pos == hi).astype(float).to_numpy()
    continuous = np.column_stack((length, zipf, surprise, relative))
    linear = np.column_stack((np.ones(len(words)), continuous, final))
    knots = np.quantile(continuous, [1/3, 2/3], axis=0)
    hinges = [np.maximum(continuous - cut, 0) for cut in knots]
    return np.column_stack((linear, *hinges, length*zipf, zipf*surprise)), knots

def fit_word_model(x, y):
    # Column scaling changes units only. Guard exact design redundancies.
    norms = np.sqrt((x*x).sum(axis=0))
    norms = np.where(norms > 0, norms, 1)
    return np.linalg.lstsq(x/norms, y, rcond=1e-12)[0]/norms

def alignment_maps(group, position, surprise, vectors, align):
    """Convert any linear combination of response-site features into three lag slopes."""
    denominator = np.var(surprise)
    maps, counts = [], []
    for lag in range(3):
        before, after = align(group, position, lag, True)
        focal = surprise[before]
        maps.append((focal-focal.mean()) @ vectors[after] / (len(before)*denominator))
        counts.append(len(before))
    return np.array(maps), counts

def direct_profile(group, pos, s, y, contrasts):
    """Reference with explicit token-key lookup and centered pair covariance."""
    index = {(i,j):k for k,(i,j) in enumerate(zip(group,pos))}
    slopes = []
    for k in range(3):
        pairs = [(i,index[(g,p+k)]) for i,(g,p) in enumerate(zip(group,pos)) if (g,p+k) in index]
        a,b = np.asarray(pairs).T
        slopes.append(np.cov(s[a], y[b], bias=True)[0,1] / np.var(s))
    return contrasts @ slopes

def construct(archive, work):
    from profiles import _aligned_indices, CONTRASTS, build_profiles
    from run import split_sentences
    from models import fold_ids
    with ZipFile(archive) as z:
        def table(name, **kwargs):
            with z.open(COMPANION+"inputs/"+name) as f: return pd.read_csv(f, sep="\t", **kwargs)
        records = table("selfpacedreading.RT.txt", quoting=csv.QUOTE_NONE, keep_default_na=False,
                        usecols=["subj_nr", *KEY, "RT"])
        records["RT"] = pd.to_numeric(records.RT, errors="coerce")
        meta = table("selfpacedreading.subj.txt")
        words = table("predictors.tsv", keep_default_na=False)
        raw_digest = hashlib.sha256(z.read(COMPANION+"inputs/selfpacedreading.RT.txt")).hexdigest()
        assert raw_digest == "3e198836132653675a155bdce2e6f94873ede9f1771765458d127c48abb58ff9"
    assert len(words)==4957 and len(records)==353584
    ids, sides = split_sentences(records)
    readers = np.sort(meta.loc[(meta.correct >= .8) & (meta.age_en == 0),"subj_nr"])
    assert len(readers)==54
    # Use displayed spelling including punctuation, as in the released lexical sensitivity.
    assert not words.duplicated(KEY[:2]).any() and len(ids)==361
    data = records.merge(words[KEY+["surprisal"]].assign(wix=np.arange(len(words))),
                         how="left", on=KEY, validate="many_to_one")
    assert np.isfinite(data[["wix","surprisal"]]).all().all()
    reference, ref_counts = build_profiles(data, sides, ids, readers, mode="exact", transform="log")
    data = data[data.subj_nr.isin(readers) & data.RT.gt(100) & data.RT.lt(3000)]
    data = data.sort_values(["subj_nr","sent_nr","word_pos"])
    assert len(data)==166594 and not data.duplicated(["subj_nr","sent_nr","word_pos"]).any()
    basis,knots = build_basis(words)
    observed = np.empty_like(reference)
    generated = {v:np.empty_like(reference) for v in ("linear","flexible")}
    pace = np.empty(reference.shape[:-1])
    for reader_index,(_,rows) in enumerate(data.groupby("subj_nr",sort=True)):
        sid = np.searchsorted(ids, rows.sent_nr.to_numpy())
        token = rows.wix.to_numpy(dtype=int)
        position = rows.word_pos.to_numpy(dtype=int)
        rt = np.log(rows.RT.to_numpy())
        x = basis[token]
        s = rows.surprisal.to_numpy()
        for part,assignment in enumerate(sides):
            masks = [assignment[sid] == j for j in range(2)]
            assert not (masks[0] & masks[1]).any() and (masks[0] | masks[1]).all()
            maps = []
            for side,mask in enumerate(masks):
                vectors = np.column_stack((x[mask],rt[mask]))
                slopes,counts = alignment_maps(sid[mask], position[mask], s[mask], vectors, _aligned_indices)
                np.testing.assert_array_equal(counts, ref_counts[part,side,reader_index])
                dc = CONTRASTS @ slopes
                observed[part,side,reader_index] = dc[:,-1]
                maps.append(dc[:,:-1])
                pace[part,side,reader_index] = rt[mask].mean()
            for src,mask in enumerate(masks):
                for model,width in (("linear",6),("flexible",x.shape[1])):
                    coef = fit_word_model(x[mask,:width], rt[mask])
                    dest = 1-src
                    prediction = maps[dest][:,:width] @ coef
                    generated[model][part,src,reader_index] = prediction
                    if reader_index in (0,26,53) and part in (0,15):
                        test = masks[dest]
                        direct = direct_profile(sid[test],position[test],s[test],x[test,:width]@coef,CONTRASTS)
                        np.testing.assert_allclose(prediction,direct,atol=2e-12,rtol=1e-9)
    np.testing.assert_allclose(observed, reference, atol=2e-12,rtol=2e-9)
    assert ref_counts[...,2].min()>=100
    np.savez_compressed(work/"design.npz", observed=observed, generated_linear=generated["linear"],
                        generated_flexible=generated["flexible"], mean_log_time=pace, readers=readers,
                        sentence_ids=ids, assignments=sides, reader_folds=fold_ids(len(readers)), knots=knots)
    return dict(readers=len(readers),sentences=len(ids),eligible_log_times=len(data),displayed_positions=len(words),
                min_lag2_pairs=int(ref_counts[...,2].min()), word_spline_knots=knots.tolist(),
                raw_record_sha256=raw_digest,
                eligible_sentence_memberships=int(data[["subj_nr","sent_nr"]].drop_duplicates().shape[0]),
                min_calibration_words=int(ref_counts[...,0].min()),max_calibration_words=int(ref_counts[...,0].max()))
