"""Predict natural-log word-reading times in held-out readers and sentences."""

import csv
import json
import os
from pathlib import Path
import sys

import numpy as np
import pandas as pd
from scipy.optimize import minimize_scalar

UCL = Path(os.environ["UCL_WORK"]).resolve()
sys.path.insert(0, str(UCL))
from profiles import _stimulus_features, build_profiles
from models import fold_ids


def load_readings():
    directory = UCL / "inputs"
    readings = pd.read_csv(
        directory / "selfpacedreading.RT.txt", sep="\t",
        usecols=["subj_nr", "sent_nr", "word_pos", "word", "RT"],
        quoting=csv.QUOTE_NONE, keep_default_na=False,
    )
    readings["RT"] = pd.to_numeric(readings.RT, errors="coerce")
    metadata = pd.read_csv(directory / "selfpacedreading.subj.txt", sep="\t")
    readers = np.sort(metadata.loc[(metadata.age_en == 0) & (metadata.correct >= .8), "subj_nr"])
    stimuli = pd.read_csv(directory / "predictors.tsv", sep="\t", keep_default_na=False)
    keys = ["sent_nr", "word_pos"]
    terms = stimuli.merge(_stimulus_features(stimuli), on=keys).sort_values(keys)
    assert terms.groupby("sent_nr").word_pos.diff().dropna().eq(1).all()
    for lag in (1, 2):
        for name in ["length", "frequency", "surprisal"]:
            terms[f"{name}{lag}"] = terms.groupby("sent_nr")[name].shift(lag)
    readings = readings.merge(terms, on=keys + ["word"], how="left", validate="many_to_one")
    assert readings.surprisal.notna().all()

    # Balance complete sentences by length and coverage before examining latencies.
    counts = readings.groupby("sent_nr").agg(
        length=("word_pos", "nunique"), coverage=("subj_nr", "nunique")
    ).reset_index()
    ordered = counts.sort_values(["length", "coverage", "sent_nr"]).sent_nr.to_numpy()
    rng = np.random.default_rng(22361)
    pools = np.concatenate([
        rng.permutation(4)[:len(ordered[start:start + 4])]
        for start in range(0, len(ordered), 4)
    ])
    sentence_ids = np.sort(ordered)
    pools = pools[np.argsort(ordered)]
    readings["pool"] = pd.Series(pools, index=sentence_ids).loc[readings.sent_nr].to_numpy()
    readings = readings[readings.subj_nr.isin(readers) & readings.RT.gt(100) & readings.RT.lt(3000)].copy()
    readings["logrt"] = np.log(readings.RT)
    return readings, readers, sentence_ids, pools


def make_moments(readings, readers, sentence_ids, pools):
    """Store reader-specific sums of products for fold fitting and scored words."""
    rotations = []
    lexical = ["length", "length1", "length2", "frequency", "frequency1", "frequency2", "relative", "final"]
    for rotation in range(4):
        calibration_pools = [rotation, (rotation + 1) % 4]
        training_pool, evaluation_pool = (rotation + 2) % 4, (rotation + 3) % 4
        # Side zero comprises ONLY the calibration sentences.
        assignments = ~np.isin(pools, calibration_pools)[None, :]
        profiles = build_profiles(readings, assignments, sentence_ids, readers)[0][0, 0]
        speed = readings[readings.pool.isin(calibration_pools)].groupby("subj_nr").logrt.agg(
            ["mean", "std"]
        ).loc[readers].to_numpy()

        pair = []
        for pool in (training_pool, evaluation_pool):
            moments, counts = [], []
            for index, reader in enumerate(readers):
                sample = readings[(readings.subj_nr == reader) & (readings.pool == pool)].dropna(subset=["surprisal2"])
                surprisal = sample[["surprisal", "surprisal1", "surprisal2"]].to_numpy() - 5
                mean, spread = speed[index]
                centered_mean = mean - 5.6
                baseline = np.column_stack([
                    np.ones(len(sample)), np.full(len(sample), centered_mean), np.full(len(sample), spread),
                    sample[lexical], surprisal, centered_mean * surprisal, spread * surprisal,
                ])
                # All models share baseline columns. The two profile coordinates
                # contribute up to six interactions with current and lagged surprisal.
                design = np.column_stack([
                    baseline, 100 * profiles[index, 0] * surprisal, 100 * profiles[index, 1] * surprisal,
                    sample.logrt - mean,
                ])
                moments.append(design.T @ design)
                counts.append(len(sample))
            pair.append((np.stack(moments), np.array(counts)))
        rotations.append(pair)
    return rotations


def solve(training_moments):
    """Fit common covariates, one personalized index, and two personalized coordinates."""
    gram = training_moments[:-1, :-1]
    cross = training_moments[:-1, -1]
    common = len(cross) - 6
    inverse = np.linalg.pinv(gram[:common, :common], hermitian=True)
    base_coef = inverse @ cross[:common]
    projection = inverse @ gram[:common, common:]
    shape_gram = gram[common:, common:] - gram[common:, :common] @ projection
    shape_cross = cross[common:] - gram[common:, :common] @ base_coef

    def fit_direction(angle):
        c, s = np.cos(angle), np.sin(angle)
        matrix = c*c*shape_gram[:3, :3] + c*s*(shape_gram[3:, :3] + shape_gram[:3, 3:]) + s*s*shape_gram[3:, 3:]
        vector = c*shape_cross[:3] + s*shape_cross[3:]
        lag_coef = np.linalg.solve(matrix, vector)
        return vector @ lag_coef, np.r_[c*lag_coef, s*lag_coef]

    step = np.pi / 24
    angles = np.arange(24) * np.pi / 24
    scores = np.array([fit_direction(angle)[0] for angle in angles])
    local_maxima = np.flatnonzero((scores >= np.roll(scores, 1)) & (scores >= np.roll(scores, -1)))
    candidates = []
    for index in local_maxima:
        optimum = minimize_scalar(
            lambda angle: -fit_direction(angle)[0],
            bounds=(angles[index] - step, angles[index] + step), method="bounded",
        )
        candidates.append(fit_direction(optimum.x))
    best_index = max(candidates, key=lambda pair: pair[0])[1]
    shape_coef = np.stack([np.zeros(6), best_index, np.linalg.solve(shape_gram, shape_cross)], axis=1)
    return np.vstack([base_coef[:, None] - projection @ shape_coef, shape_coef, -np.ones(3)])


def score(rotations, weights, reader_folds):
    losses = np.zeros(3)
    count = 0
    for (training, _), (evaluation, n_words) in rotations:
        for fold in range(5):
            train_weights = (reader_folds != fold) * weights
            test_weights = (reader_folds == fold) * weights
            coefficients = solve(np.einsum("r,rij->ij", train_weights, training))
            test_moments = np.einsum("r,rij->ij", test_weights, evaluation)
            losses += np.einsum("im,ij,jm->m", coefficients, test_moments, coefficients)
            count += test_weights @ n_words
    return losses / count


def summarize(loss):
    # Two fractional MSE reductions followed by two absolute log-time RMSE differences.
    return np.r_[1 - loss[2] / loss[:2], np.sqrt(loss[:2]) - np.sqrt(loss[2])]


def main():
    out = Path(os.environ["RESULT_DIR"]).resolve()
    out.mkdir(parents=True, exist_ok=True)
    readings, readers, sentence_ids, pools = load_readings()
    rotations = make_moments(readings, readers, sentence_ids, pools)
    reader_folds = fold_ids(len(readers))[0]
    np.savez(out / "moments.npz", tr=np.stack([p[0][0] for p in rotations]),
             te=np.stack([p[1][0] for p in rotations]), n=np.stack([p[1][1] for p in rotations]),
             folds=reader_folds)
    loss = score(rotations, np.ones(len(readers)), reader_folds)
    rng = np.random.default_rng(22362)
    weights = rng.multinomial(len(readers), np.ones(len(readers))/len(readers), 499)
    draws = [summarize(score(rotations, weight, reader_folds)) for weight in weights]
    result = dict(n_readers=len(readers), word_responses=sum(p[1][1].sum().item() for p in rotations),
                  mse=loss.tolist(), point=summarize(loss).tolist(),
                  interval=np.quantile(draws, [.025, .975], axis=0).tolist(), draws=len(draws))
    (out / "results.json").write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    main()
