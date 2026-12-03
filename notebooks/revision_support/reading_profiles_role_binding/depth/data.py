"""Exact UCL inputs, frozen sentence splits and nested calibration sets."""
import csv
from hashlib import sha256
from io import BytesIO
from pathlib import PurePosixPath
from zipfile import ZipFile

import numpy as np
import pandas as pd

HASHES = {
    "selfpacedreading.RT.txt": "3e198836132653675a155bdce2e6f94873ede9f1771765458d127c48abb58ff9",
    "selfpacedreading.subj.txt": "a3f43a6343c66524d07d8a383b43c844d770882db76d22c670fb0611c542a16c",
    "predictors.tsv": "65fe957176dc04e7bd5443a2464c1a55a1dc6413675844ee813a797491b521ab",
}
SPLIT_HASH = "28837e6bab527da0c4e239f0e2624c59811e014bb34b7d67b1e86c464e20d9e5"
DEPTHS = (12, 24, 36, 48, "all")
CONTRASTS = np.array([[-1, 0, 1], [1, -2, 1]]) / np.sqrt([[2], [6]])
SCHEDULES = 8


def read_input(z, name):
    members = [n for n in z.namelist() if PurePosixPath(n).name == name]
    if len(members) != 1:
        raise ValueError(f"Expected exactly one member named {name}")
    stream = z.read(members[0])
    if sha256(stream).hexdigest() != HASHES[name]:
        raise ValueError(f"Unexpected hash for {name}")
    return pd.read_csv(BytesIO(stream), sep="\t", quoting=csv.QUOTE_NONE, keep_default_na=False)


def splits_from_layout(rt):
    layout = rt.groupby("sent_nr").agg(length=("word_pos","nunique"),coverage=("subj_nr","nunique")).reset_index()
    ordered = layout.sort_values(["length","coverage","sent_nr"]).sent_nr.to_numpy()
    sentence_ids = np.sort(ordered)
    table = pd.DataFrame({"sent_nr": sentence_ids})
    for i in range(16):
        rng = np.random.default_rng(9100+i)
        flips = rng.integers(2,size=len(ordered)//2)
        sides = np.r_[np.column_stack([flips,1-flips]).ravel(),rng.integers(2)]
        table[f"split_{i+1}"] = sides[np.argsort(ordered)]
    if sha256(table.to_csv(index=False,lineterminator="\n").encode()).hexdigest() != SPLIT_HASH:
        raise ValueError("Reconstructed sentence partitions differ from the archived table")
    return sentence_ids, table.iloc[:,1:].to_numpy().T


def sentence_moments(x, y):
    # Common denominator followed by (count, xsum, ysum, xysum) at each lag.
    parts = [len(x), x.sum(), x@x]
    for k in range(3):
        a, b = x[:len(x)-k] if len(x)>k else x[:0], y[k:]
        parts.extend([len(a), a.sum(), b.sum(), a@b])
    return np.array(parts)


def contrasts(m):
    count = m[...,0]
    variance = m[...,2]/count-(m[...,1]/count)**2
    terms = m[...,3:].reshape(*m.shape[:-1],3,4)
    n,sx,sy,sxy = np.moveaxis(terms,-1,0)
    if np.any(n < 5) or np.any(variance <= 0):
        raise ValueError("Unsupported calibration score; cohort deletion is not allowed")
    slopes = (sxy/n - sx*sy/n**2)/variance[...,None]
    return slopes@CONTRASTS.T


def construct(archive):
    with ZipFile(archive) as z:
        rt=read_input(z,"selfpacedreading.RT.txt")
        meta=read_input(z,"selfpacedreading.subj.txt")
        words=read_input(z,"predictors.tsv")
    sentences, splits=splits_from_layout(rt)
    readers=np.sort(meta.loc[meta.age_en.eq(0)&meta.correct.ge(.8),"subj_nr"].to_numpy())
    if len(readers)!=54: raise ValueError("Unexpected primary cohort")
    length=words.groupby("sent_nr").word_pos.nunique().loc[sentences].to_numpy()
    key=["sent_nr","word_pos","word"]
    rt=rt[rt.subj_nr.isin(readers)].merge(words[key+["surprisal"]],on=key,validate="many_to_one",how="left")
    if rt.surprisal.isna().any(): raise ValueError("Stimulus mismatch")
    rt["RT"]=pd.to_numeric(rt.RT,errors="coerce")
    rt=rt[rt.RT.gt(100)&rt.RT.lt(3000)].sort_values(["subj_nr","sent_nr","word_pos"])
    if len(rt)!=166594 or rt.duplicated(["subj_nr","sent_nr","word_pos"]).any():
        raise ValueError("Unexpected retained token records")
    rt["y"]=np.log(rt.RT)
    moments=np.zeros((len(readers),len(sentences),15))
    for (r,s),rows in rt.groupby(["subj_nr","sent_nr"],sort=False):
        moments[np.searchsorted(readers,r),np.searchsorted(sentences,s)] = sentence_moments(
            rows.surprisal.to_numpy(),rows.y.to_numpy())
    shape=(len(DEPTHS),len(splits),2,SCHEDULES,len(readers))
    profiles=np.empty((*shape,2))
    workloads=np.empty((*shape,3),dtype=int)
    rng_check=False
    for j, split in enumerate(splits):
        for side in range(2):
            for ri,r in enumerate(readers):
                eligible=np.flatnonzero((moments[ri,:,0]>0)&(split==side))
                order=eligible[np.lexsort((sentences[eligible],length[eligible]))]
                if len(order)<48: raise ValueError("Cannot attain common depth")
                strata=np.array_split(order,12)
                selected=[]
                for h,stratum in enumerate(strata):
                    rng=np.random.default_rng(np.random.SeedSequence([20261201,int(r),j+1,side,h]))
                    perm=rng.permutation(stratum)
                    starts=np.arange(SCHEDULES)*len(perm)//SCHEDULES
                    selected.append(perm[(starts[:,None]+np.arange(4))%len(perm)])
                selected=np.stack(selected,axis=1)  # schedule, stratum, position
                for k,depth in enumerate(DEPTHS):
                    if depth=="all":
                        sums=np.broadcast_to(moments[ri,eligible].sum(0),(SCHEDULES,15))
                        size=len(eligible)
                    else:
                        ids=selected[:,:,:k+1].reshape(SCHEDULES,-1)
                        sums=moments[ri,ids].sum(axis=1)
                        size=depth
                    profiles[k,j,side,:,ri]=contrasts(sums)
                    workloads[k,j,side,:,ri]=np.column_stack([np.full(SCHEDULES,size),sums[:,0],sums[:,11]])
                    # Independent word-level covariance on one formerly unseen 12-sentence subset.
                    if not rng_check and depth==12:
                        ids0=sentences[ids[0]]
                        source=rt[rt.subj_nr.eq(r)&rt.sent_nr.isin(ids0)]
                        x=source.surprisal.to_numpy()
                        slopes=[]
                        for lag in range(3):
                            y=source.groupby("sent_nr").y.shift(-lag).to_numpy()
                            mask=np.isfinite(y)
                            slopes.append(np.cov(x[mask],y[mask],ddof=0)[0,1]/x.var())
                        np.testing.assert_allclose(profiles[k,j,side,0,ri],CONTRASTS@slopes,atol=2e-12,rtol=0)
                        rng_check=True
    if workloads[-1,...,2].min()<100 or not np.isfinite(profiles).all():
        raise ValueError("Incomplete target or invalid calibration profile")
    return profiles,workloads
