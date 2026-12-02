"""Fixed-design, sentence-clustered CR0 score precision for both shape contrasts."""

import os
import sys
import csv
import json
from pathlib import Path
import numpy as np
import pandas as pd

root = Path(os.environ["UCL_WORK"])
sys.path.insert(0, str(root))
from run import split_sentences
from profiles import _stimulus_features, _aligned_indices, CONTRASTS

inputs = root / "inputs"
rt = pd.read_csv(
    inputs / "selfpacedreading.RT.txt",
    sep="\t",
    quoting=csv.QUOTE_NONE,
    keep_default_na=False,
    usecols=["subj_nr", "sent_nr", "word_pos", "word", "RT"],
)
rt.RT = pd.to_numeric(rt.RT, errors="coerce")
ids, assign = split_sentences(rt)
meta = pd.read_csv(inputs / "selfpacedreading.subj.txt", sep="\t")
readers = np.sort(meta.loc[(meta.age_en == 0) & (meta.correct >= 0.8), "subj_nr"])
key = ["sent_nr", "word_pos", "word"]
pred = pd.read_csv(inputs / "predictors.tsv", sep="\t", keep_default_na=False)
m = rt.merge(pred[key + ["surprisal"]], on=key, validate="many_to_one").merge(
    _stimulus_features(rt[key]), on=key[:2], validate="many_to_one"
)
m = m[m.subj_nr.isin(readers) & m.RT.gt(100) & m.RT.lt(3000)].sort_values(
    ["subj_nr", "sent_nr", "word_pos"]
)
se = np.empty((len(assign), 2, len(readers), 2, 2))
raw = np.empty((len(assign), 2, len(readers), 2, 2))
for i, (reader, r) in enumerate(m.groupby("subj_nr")):
    g = np.searchsorted(ids, r.sent_nr)
    x = r.surprisal.to_numpy()
    y = np.log(r.RT.to_numpy())
    pos = r.word_pos.to_numpy()
    leng, rel, fr, fin = r[["length", "relative", "frequency", "final"]].to_numpy().T
    pairs = []
    for k in range(3):
        a, b = _aligned_indices(g, pos, k, True)
        pairs.append(
            (
                g[a],
                x[a],
                y[b],
                np.stack(
                    [
                        np.ones(len(a)),
                        leng[a],
                        leng[b],
                        rel[a],
                        rel[b],
                        fin[b],
                        fr[a],
                        fr[b],
                    ],
                    axis=1,
                ),
            )
        )
    for p, assignment in enumerate(assign):
        for h in range(2):
            var = x[assignment[g] == h].var()
            inf = np.zeros((len(ids), 3, 2))
            co = np.empty((3, 2))
            for k, (gg, xx, yy, zz) in enumerate(pairs):
                keep = assignment[gg] == h
                v, z = xx[keep], zz[keep]
                w = yy[keep]
                group = gg[keep]
                xc = v - v.mean()
                yc = w - w.mean()
                beta = (xc @ yc) / (xc @ xc)
                denominator = len(xc) * var
                inf[:, k, 0] = (
                    np.bincount(group, xc * (yc - beta * xc), minlength=len(ids))
                    / denominator
                )
                co[k, 0] = (xc @ yc) / denominator
                xy = np.column_stack([v, w])
                resid = xy - z @ np.linalg.lstsq(z, xy, rcond=None)[0]
                rx, ry = resid.T
                bx = rx @ ry / (rx @ rx)
                co[k, 1] = bx
                inf[:, k, 1] = np.bincount(
                    group, rx * (ry - bx * rx), minlength=len(ids)
                ) / (rx @ rx)
            f = np.einsum("skm,ck->smc", inf, CONTRASTS)
            raw[p, h, i] = co.T @ CONTRASTS.T
            se[p, h, i] = np.sqrt(np.sum(f * f, axis=0))
d = np.load(Path(os.environ["RESULT_DIR"]) / "components.npz")
np.testing.assert_allclose(raw[:, :, :, 0], d["exact"], atol=1e-10)
np.testing.assert_allclose(raw[:, :, :, 1], d["partial"], atol=1e-10)
ratio = se[:, :, :, 1] / se[:, :, :, 0]
result = {
    "adjusted_to_exact_se_median": np.median(ratio, axis=(0, 1, 2)).tolist(),
    "q10_by_coordinate": np.quantile(ratio, 0.1, axis=(0, 1, 2)).tolist(),
    "q90_by_coordinate": np.quantile(ratio, 0.9, axis=(0, 1, 2)).tolist(),
    "exact_adjusted_median_se_by_coordinate": np.median(se, axis=(0, 1, 2)).tolist(),
    "fraction_larger": np.mean(ratio > 1, axis=(0, 1, 2)).tolist(),
}
(Path(os.environ["RESULT_DIR"]) / "precision.json").write_text(
    json.dumps(result, indent=2)
)
print(result)
