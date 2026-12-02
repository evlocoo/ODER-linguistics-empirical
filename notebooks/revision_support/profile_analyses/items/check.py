"""Predict profiles for readers and sentence pools absent from training."""

import os
from pathlib import Path
import csv
import json
import sys
import itertools
import numpy as np
import pandas as pd

sys.path.insert(0, os.environ["UCL_WORK"])
from profiles import build_profiles
from models import fold_ids, fit_predict


def make():
    root = Path(os.environ["UCL_WORK"]) / "inputs"
    df = pd.read_csv(
        root / "selfpacedreading.RT.txt",
        sep="\t",
        usecols=["subj_nr", "sent_nr", "word_pos", "word", "RT"],
        quoting=csv.QUOTE_NONE,
        keep_default_na=False,
    )
    df["RT"] = pd.to_numeric(df.RT, errors="coerce")
    pred = pd.read_csv(root / "predictors.tsv", sep="\t", keep_default_na=False)
    df = df.merge(
        pred[["sent_nr", "word_pos", "word", "surprisal"]],
        on=["sent_nr", "word_pos", "word"],
        how="left",
        validate="many_to_one",
    )
    assert np.isfinite(df.surprisal).all()
    meta = pd.read_csv(root / "selfpacedreading.subj.txt", sep="\t")
    ids = np.sort(meta[meta.correct.ge(0.8) & meta.age_en.eq(0)].subj_nr)
    items = (
        df.groupby("sent_nr")
        .agg(length=("word_pos", "nunique"), coverage=("subj_nr", "nunique"))
        .reset_index()
        .sort_values(["length", "coverage", "sent_nr"])
        .sent_nr.to_numpy()
    )
    sets = []
    for seed in range(9210, 9226):
        gen = np.random.default_rng(seed)
        seq = np.r_[
            np.concatenate([gen.permutation(4) for _ in range(len(items) // 4)]),
            gen.permutation(4)[: len(items) % 4],
        ]
        sets.append(seq[np.argsort(items)])
    sets = np.array(sets)
    qlist = np.stack([sets != q for q in range(4)], axis=1).reshape(-1, len(items))
    sp, c = build_profiles(
        df, qlist, np.sort(items), ids, mode="retained", transform="log"
    )
    p = sp[:, 0].reshape(len(sets), 4, len(ids), 2)
    c = c[:, 0].reshape(len(sets), 4, len(ids), 3)[..., 2]
    assert np.isfinite(p).all() and c.min() >= 100
    np.savez(
        Path(os.environ["RESULT_DIR"]) / "profiles.npz",
        p=p,
        sets=sets,
        readers=ids,
        item_ids=np.sort(items),
        lag2=c,
    )
    return p


pairs = list(itertools.permutations(range(4), 2))


def fast(p, nboot=499):
    # Batch reader weights, material partitions, and ordered training pairs.
    p = p.transpose(2, 0, 1, 3)
    n, P = p.shape[:2]
    a = np.concatenate([np.ones((n, P, 1)), p.reshape(n, P, 8)], axis=2)
    bank = (a[:, :, :, None] * a[:, :, None, :]).reshape(n, -1)
    w = np.vstack(
        [np.ones(n), np.random.default_rng(20261121).multinomial(n, [1 / n] * n, nboot)]
    )
    foldsets = fold_ids(n)
    train_idx = []
    zero_idx = []
    one_idx = []

    def idx(s, t):
        return [0, 2 * s + 1, 2 * s + 2, 2 * t + 1, 2 * t + 2]

    for k, l in pairs:
        u, v = sorted(set(range(4)) - {k, l})
        train_idx.append(idx(k, l))
        zero_idx.append(idx(u, v))
        one_idx.append(idx(v, u))
    ti, zi, oi = map(np.array, (train_idx, zero_idx, one_idx))

    def pick(mat, inds):
        return mat[..., inds[:, :, None], inds[:, None, :]]

    result = []
    for start in range(0, len(w), 24):
        ww = w[start : start + 24]
        total = (ww @ bank).reshape(-1, P, 9, 9)
        losses = np.zeros((len(ww), P, 2, 2))
        for ids in foldsets:
            for f in range(5):
                mask = ids == f
                Te = (ww[:, mask] @ bank[mask]).reshape(-1, P, 9, 9)
                Tr = pick(total - Te, ti)
                ntr = Tr[..., 0, 0]
                mu = Tr[..., 0, 1:] / ntr[..., None]
                cov = (
                    Tr[..., 1:, 1:] / ntr[..., None, None]
                    - mu[..., None, :] * mu[..., :, None]
                )
                sd = np.sqrt(np.diagonal(cov, axis1=-2, axis2=-1))
                corr = cov / sd[..., None, :] / sd[..., :, None]
                b = corr[..., 0, 1][..., None, None]
                xy = corr[..., :2, 2:]
                coef = (xy - b * xy[..., ::-1, :]) / (1 - b**2)
                fit_scatter = np.swapaxes(xy, -1, -2) @ coef
                # Closed-form spectral projector for a symmetric 2x2 matrix
                delta = fit_scatter[..., 0, 0] - fit_scatter[..., 1, 1]
                u = 2 * fit_scatter[..., 0, 1]
                norm = np.sqrt(delta**2 + u**2)
                assert np.all(norm > 0)
                h = 0.5 * (1 + delta / norm)
                k = 0.5 * u / norm
                proj = np.stack([h, k, k, 1 - h], axis=-1).reshape(*h.shape, 2, 2)
                reduced = coef @ proj
                for scen, raw in enumerate(
                    ((pick(Te, zi) + pick(Te, oi)) * 0.5, pick(Te, ti))
                ):
                    ss = (
                        raw[..., 1:, 1:]
                        - mu[..., :, None] * raw[..., None, 0, 1:]
                        - raw[..., 1:, 0, None] * mu[..., None, :]
                        + raw[..., 0, 0, None, None]
                        * mu[..., :, None]
                        * mu[..., None, :]
                    )
                    ss = ss / sd[..., :, None] / sd[..., None, :]
                    for m, cc in enumerate((coef, reduced)):
                        sse = (
                            np.trace(ss[..., 2:, 2:], axis1=-1, axis2=-2)
                            - 2 * (cc * ss[..., :2, 2:]).sum(axis=(-2, -1))
                            + (cc * (ss[..., :2, :2] @ cc)).sum(axis=(-2, -1))
                        )
                        losses[:, :, scen, m] += sse.sum(axis=-1)
        result.append(1 - losses[:, :, :, 0] / losses[:, :, :, 1])
    return np.concatenate(result)


def direct(p):
    ans = np.zeros((len(p), 2, 2))
    for i, pp in enumerate(p):
        for ids in fold_ids(pp.shape[1]):
            for f in range(5):
                tr, te = ids != f, ids == f
                for k, l in pairs:
                    u, v = sorted(set(range(4)) - {k, l})
                    for a, b, sc, w in [(u, v, 0, 0.5), (v, u, 0, 0.5), (k, l, 1, 1)]:
                        pr, mean, sd = fit_predict(pp[k, tr], pp[l, tr], pp[a, te])
                        sq = (
                            pr[:, :, [0, 1]] - (pp[b, te] - mean)[:, None, :] / sd
                        ) ** 2
                        ans[i, sc] += sq[:, [3, 0]].sum(axis=(0, 2)) * w
    return 1 - ans[:, :, 0] / ans[:, :, 1]


if __name__ == "__main__":
    p = make()
    draws = fast(p)
    check = direct(p[:1])
    np.testing.assert_allclose(check, draws[0, :1], rtol=1e-8, atol=1e-10)
    m = np.median(draws, axis=1)
    js = {
        "disjoint_gain": m[0, 0],
        "same_pool_gain": m[0, 1],
        "percentiles_reader": np.quantile(m[1:], [0.025, 0.975], axis=0).tolist(),
        "point_partitions": draws[0].tolist(),
        "material_minus_same": m[0, 0] - m[0, 1],
        "interval_difference": np.quantile(
            m[1:, 0] - m[1:, 1], [0.025, 0.975]
        ).tolist(),
        "invalid_draws": int((~np.isfinite(m)).any(axis=1).sum()),
        "min_lag2": int(
            np.load(Path(os.environ["RESULT_DIR"]) / "profiles.npz")["lag2"].min()
        ),
        "n_readers": p.shape[2],
    }
    print(json.dumps(js, indent=2))
    (Path(os.environ["RESULT_DIR"]) / "results.json").write_text(
        json.dumps(js, indent=2)
    )
