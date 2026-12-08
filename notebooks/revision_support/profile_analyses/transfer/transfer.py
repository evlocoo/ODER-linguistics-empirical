"""Train once on Natural Stories and evaluate frozen full and reduced-rank maps on UCL."""

import os
import csv
import json
import sys
from pathlib import Path
import numpy as np
import pandas as pd

ucl = Path(os.environ["UCL_WORK"])
release = Path(os.environ["SEMANTIC_TIMING_RELEASE"])
sys.path.insert(0, str(ucl))
sys.path.insert(0, os.environ["OPERATOR_CHECKS"])
from profiles import build_profiles, CONTRASTS
from run import split_sentences
from checks import published_profiles
from models import _predict


def load(mode="retained"):
    external = ucl / "inputs"
    rt = pd.read_csv(
        external / "selfpacedreading.RT.txt",
        sep="\t",
        usecols=["subj_nr", "sent_nr", "word_pos", "word", "RT"],
        quoting=csv.QUOTE_NONE,
        keep_default_na=False,
    )
    rt.RT = pd.to_numeric(rt.RT, errors="coerce")
    ids, sides = split_sentences(rt)
    meta = pd.read_csv(external / "selfpacedreading.subj.txt", sep="\t")
    matched = rt.merge(
        pd.read_csv(
            external / "predictors.tsv",
            sep="\t",
            keep_default_na=False,
            on_bad_lines="error",
        )[["sent_nr", "word_pos", "word", "surprisal"]],
        on=["sent_nr", "word_pos", "word"],
        validate="many_to_one",
    )
    assert len(rt) == len(matched) and np.isfinite(matched.surprisal).all()
    readers = np.sort(meta.loc[meta.correct.ge(0.8) & meta.age_en.eq(0), "subj_nr"])
    tar, counts = build_profiles(
        matched,
        sides,
        ids,
        readers,
        mode=mode,
        stimuli=matched[["sent_nr", "word_pos", "word"]].drop_duplicates(),
    )
    assert counts[..., 2].min() >= 100 and len(readers) == 54
    slopes, _, _ = published_profiles(release)
    src = slopes[:, 0] @ CONTRASTS.T
    assert src.shape == (125, 2, 96, 2)
    # published_profiles sorts transform labels before forming its transform axis.
    transforms = pd.read_csv(
        release / "secondary_sensitivities/outputs/spr/spr_raw_slope_registry.csv",
        usecols=["rt_transform"],
    ).rt_transform.unique()
    assert sorted(transforms) == ["log", "raw"]
    return src, tar


def fit(train, w):
    # A and B both act as source. Remove split/side-specific means when estimating
    # cross-reader slopes; apply a single, symmetric training-only intercept.
    w = w / w.sum()
    m = np.einsum("psni,n->psi", train, w)
    intercept = m.mean(axis=(0, 1))
    centered = train - m[:, :, None, :]
    gram = np.einsum("psni,psnj,n->ij", centered, centered, w) / (2 * len(train))
    cross = np.einsum("psni,psnj,n->ij", centered, centered[:, ::-1], w) / (
        2 * len(train)
    )
    sd = np.sqrt(np.diag(gram))
    gr = gram / (sd[:, None] * sd[None, :])
    cr = cross / (sd[:, None] * sd[None, :])
    full = np.linalg.solve(gr, cr)
    _, vec = np.linalg.eigh(full.T @ gr @ full)
    proj = vec[:, -1:]
    rank = full @ proj @ proj.T
    return intercept, sd, full, rank


def evaluate(target, w, b):
    mu, sd, full, rank = b
    w = w / w.sum()
    x = (target - mu) / sd
    y = x[:, ::-1]
    results = []
    for bmap in (full, rank, np.zeros((2, 2))):
        e = y - x @ bmap
        per_partition_loss = np.einsum("psni,psni,n->p", e, e, w)
        # Equivalent to evaluating every reader-pair difference. Constant factors
        # cancel in ratios. Nothing about the frozen map is recalibrated.
        emean = np.einsum("psni,n->psi", e, w)
        contrast_loss = per_partition_loss - (emean**2).sum(axis=(1, 2))
        results.append(np.stack([per_partition_loss, contrast_loss]))
    f, r, z = results
    return np.stack([1 - f / r, 1 - f / z, 1 - r / z])


def run():
    source, target = load()
    core = fit(source, np.ones(source.shape[2]))
    point = evaluate(target, np.ones(target.shape[2]), core)
    # Verify training against independent full/rank-one native implementation
    # on an explicit stack of all centered source partition-directions.
    scale_check = source - source.mean(axis=2, keepdims=True)
    x = scale_check.reshape(-1, 2)
    y = scale_check[:, ::-1].reshape(-1, 2)
    pred, ym, ys = _predict(x[None], y[None], x[:16][None], np.ones(len(x)))
    np.testing.assert_allclose(pred[0, :, 3], (x[:16] / core[1]) @ core[2], atol=1e-10)
    np.testing.assert_allclose(pred[0, :, 0], (x[:16] / core[1]) @ core[3], atol=1e-10)
    # Verify pair-difference loss independently on first partition.
    p = (target[0] - core[0]) / core[1]
    x = p[:, :, None] - p[:, None, :]
    dif = [np.square(x[::-1] - x @ b).sum() for b in core[2:]]
    np.testing.assert_allclose(point[0, 1, 0], 1 - dif[0] / dif[1])
    rng = np.random.default_rng(20261122)
    n = source.shape[2]
    nt = target.shape[2]
    boots = []
    for j in range(1999):
        w = rng.multinomial(n, np.ones(n) / n)
        wt = rng.multinomial(nt, np.ones(nt) / nt)
        boots.append(np.median(evaluate(target, wt, fit(source, w)), axis=-1))
    med = np.median(point, axis=-1)
    ci = np.quantile(boots, [0.025, 0.975], axis=0)
    out = dict(
        estimators=[
            "full vs source rank1",
            "full vs source mean",
            "source rank1 vs source mean",
        ],
        metrics=["absolute prediction", "all pairwise reader differences"],
        mu=core[0].tolist(),
        sd=core[1].tolist(),
        full=core[2].tolist(),
        rank1=core[3].tolist(),
        point=med.tolist(),
        ci=ci.tolist(),
        positive_splits=(point > 0).sum(axis=-1).tolist(),
        split_min=point.min(axis=-1).tolist(),
        split_max=point.max(axis=-1).tolist(),
        uclmean=target.mean(axis=(0, 1, 2)).tolist(),
    )
    print(json.dumps(out, indent=2), flush=True)
    (Path(os.environ["RESULT_DIR"]) / "results.json").write_text(
        json.dumps(out, indent=2)
    )


if __name__ == "__main__":
    run()
