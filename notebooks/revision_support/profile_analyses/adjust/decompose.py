"""Partition the exact UCL covariance numerator on identical observed pairs."""

import os
import argparse
import csv
import json
import sys
from pathlib import Path
import numpy as np
import pandas as pd


def construct(rt, inputs, release):
    sys.path.insert(0, str(release))
    from profiles import _stimulus_features, _aligned_indices, CONTRASTS, build_profiles
    from run import split_sentences

    ids, assign = split_sentences(rt)
    meta = pd.read_csv(inputs / "selfpacedreading.subj.txt", sep="\t")
    readers = np.sort(meta.loc[(meta.age_en == 0) & (meta.correct >= 0.8), "subj_nr"])
    keys = ["sent_nr", "word_pos", "word"]
    words = rt[keys].drop_duplicates()
    pred = pd.read_csv(inputs / "predictors.tsv", sep="\t", keep_default_na=False)
    full = rt.merge(pred[keys + ["surprisal"]], on=keys, validate="many_to_one")
    exact, counts = build_profiles(
        full, assign, ids, readers, mode="exact", transform="log", stimuli=words
    )
    adj, acounts = build_profiles(
        full, assign, ids, readers, mode="adjusted", transform="log", stimuli=words
    )
    assert np.array_equal(counts, acounts)
    f = (
        full[full.subj_nr.isin(readers) & full.RT.gt(100) & full.RT.lt(3000)]
        .merge(_stimulus_features(words), on=keys[:2], validate="many_to_one")
        .sort_values(["subj_nr", "sent_nr", "word_pos"])
    )
    n, m = len(readers), len(ids)
    group = np.searchsorted(readers, f.subj_nr) * m + np.searchsorted(ids, f.sent_nr)
    sel = np.stack([assign == 0, assign == 1], axis=1).reshape(-1, m)

    def pool(g, *xs):
        arr = (
            np.stack([np.bincount(g, weights=x, minlength=n * m) for x in xs], axis=-1)
            .reshape(n, m, -1)
            .transpose(1, 0, 2)
        )
        return (sel @ arr.reshape(m, -1)).reshape(16, 2, n, -1)

    s = f.surprisal.to_numpy()
    y = np.log(f.RT.to_numpy())
    pos = f.word_pos.to_numpy()
    length, relative, freq, final = (
        f[["length", "relative", "frequency", "final"]].to_numpy().T
    )
    total, sx, sxx = np.moveaxis(pool(group, None, s, s * s), -1, 0)
    var = sxx / total - (sx / total) ** 2
    dat = {
        key: []
        for key in [
            "aligned",
            "orthogonal",
            "exact",
            "partial",
            "information_fraction",
            "pair_marginal",
            "variance_ratio",
        ]
    }
    for k in range(3):
        a, b = _aligned_indices(group, pos, k, True)
        g = group[a]
        x = s[a]
        o = y[b]
        z = np.stack(
            (
                np.ones(len(x)),
                length[a],
                length[b],
                relative[a],
                relative[b],
                final[b],
                freq[a],
                freq[b],
            ),
            axis=1,
        )
        ij = np.triu_indices(z.shape[1])
        fields = [z[:, i] * z[:, j] for i, j in zip(*ij)]
        fields += [x * c for c in z.T] + [o * c for c in z.T] + [x * x, x * o, o * o]
        sums = pool(g, *fields)
        q = len(ij[0])
        gram = np.empty(sums.shape[:-1] + (8, 8))
        gram[..., ij[0], ij[1]] = sums[..., :q]
        gram[..., ij[1], ij[0]] = sums[..., :q]
        zx = sums[..., q : q + 8]
        zy = sums[..., q + 8 : q + 16]
        xx, xy, yy = np.moveaxis(sums[..., -3:], -1, 0)
        xfit = np.einsum(
            "...ij,...j->...i", np.linalg.pinv(gram, rcond=1e-12, hermitian=True), zx
        )
        delta = xy - (zx[..., 0] * zy[..., 0]) / gram[..., 0, 0]
        fullxx = xx - zx[..., 0] ** 2 / gram[..., 0, 0]
        ssr = xx - np.sum(xfit * zx, axis=-1)
        remain = xy - np.sum(xfit * zy, axis=-1)
        denominator = gram[..., 0, 0] * var
        for key, v in [
            ("aligned", (delta - remain) / denominator),
            ("orthogonal", remain / denominator),
            ("exact", delta / denominator),
            ("partial", remain / ssr),
            ("information_fraction", ssr / fullxx),
            ("pair_marginal", delta / fullxx),
            ("variance_ratio", ssr / denominator),
        ]:
            dat[key].append(v)
    result = {key: np.stack(v, axis=-1) for key, v in dat.items()}
    for key in ["aligned", "orthogonal", "exact", "partial", "pair_marginal"]:
        result[key] = result[key] @ CONTRASTS.T
    np.testing.assert_allclose(result["exact"], exact, atol=1e-12)
    np.testing.assert_allclose(result["partial"], adj, atol=1e-11)
    np.testing.assert_allclose(
        result["aligned"] + result["orthogonal"], result["exact"], atol=1e-14
    )
    return result


def evaluate(d):
    from run import score

    n = d["exact"].shape[2]
    rng = np.random.default_rng(20261122)
    weights = (
        np.r_[np.ones((1, n)), rng.multinomial(n, np.full(n, 1 / n), size=1999)] / n
    )

    def cov(a, b):
        # arrays partition x reader x contrast; value per reader resample.
        return np.einsum("pnj,wn->pwj", a * b, weights) - np.einsum(
            "pnj,wn->pwj", a, weights
        ) * np.einsum("pnj,wn->pwj", b, weights)

    def pack(v):
        med = np.median(v, axis=0)
        return {
            "point": med[0].tolist(),
            "reader_ci95": np.quantile(med[1:], [0.025, 0.975], axis=0).T.tolist(),
        }

    total = cov(d["exact"][:, 0], d["exact"][:, 1])
    norm = np.sqrt(
        cov(d["exact"][:, 0], d["exact"][:, 0])
        * cov(d["exact"][:, 1], d["exact"][:, 1])
    )
    components = {}
    for a, b in [
        ("aligned", "aligned"),
        ("aligned", "orthogonal"),
        ("orthogonal", "aligned"),
        ("orthogonal", "orthogonal"),
    ]:
        components[a + " x " + b] = cov(d[a][:, 0], d[b][:, 1])
    np.testing.assert_allclose(sum(components.values()), total, atol=1e-12)
    out = {
        "remaining_predictor_SS_fraction_by_lag_median": np.median(
            d["information_fraction"], axis=(0, 1, 2)
        ).tolist(),
        "arithmetic": {},
        "components": {},
    }
    for key, v in components.items():
        out["arithmetic"][key] = pack(v / norm)
    out["arithmetic"]["mixed terms"] = pack(
        (components["aligned x orthogonal"] + components["orthogonal x aligned"]) / norm
    )
    out["arithmetic"]["total"] = pack(total / norm)
    out["arithmetic"]["aligned share of total"] = pack(
        components["aligned x aligned"] / total
    )
    for key in ["exact", "aligned", "orthogonal", "partial", "pair_marginal"]:
        x = d[key][:, 0]
        y = d[key][:, 1]
        correlation = cov(x, y) / np.sqrt(cov(x, x) * cov(y, y))
        metrics = score(d[key], False)
        out["components"][key] = {
            "same_coordinate_recurrence": pack(correlation),
            "rank1_gain": metrics["rank1"]["gain"],
            "endpoint_gain": metrics["endpoint"]["gain"],
        }
    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "release", type=Path, nargs="?", default=Path(os.environ["UCL_WORK"])
    )
    parser.add_argument(
        "output",
        type=Path,
        nargs="?",
        default=Path(os.environ["RESULT_DIR"]) / "result.json",
    )
    args = parser.parse_args()
    inputs = args.release / "inputs"
    rt = pd.read_csv(
        inputs / "selfpacedreading.RT.txt",
        sep="\t",
        quoting=csv.QUOTE_NONE,
        keep_default_na=False,
        usecols=["subj_nr", "sent_nr", "word_pos", "word", "RT"],
    )
    rt["RT"] = pd.to_numeric(rt.RT, errors="coerce")
    values = construct(rt, inputs, args.release)
    np.savez(Path(os.environ["RESULT_DIR"]) / "components.npz", **values)
    result = evaluate(values)
    args.output.write_text(json.dumps(result, indent=2))
    print(json.dumps(result, indent=1))
