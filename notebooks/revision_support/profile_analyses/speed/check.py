"""Test whether independent usual reading speed accounts for profile prediction in UCL."""
import csv
import json
import os
from pathlib import Path
import sys

import numpy as np
import pandas as pd

UCL = Path(os.environ["UCL_WORK"]).resolve()
sys.path.insert(0, str(UCL))
from run import split_sentences
from profiles import build_profiles
from models import fold_ids
from rank_ci import rank_gain_ci


def load_design():
    inputs = UCL / "inputs"
    readings = pd.read_csv(
        inputs / "selfpacedreading.RT.txt", sep="\t",
        usecols=["subj_nr", "sent_nr", "word_pos", "word", "RT"],
        quoting=csv.QUOTE_NONE, keep_default_na=False,
    )
    readings["RT"] = pd.to_numeric(readings.RT, errors="coerce")
    metadata = pd.read_csv(inputs / "selfpacedreading.subj.txt", sep="\t")
    readers = np.sort(metadata.loc[metadata.correct.ge(.8) & metadata.age_en.eq(0), "subj_nr"])
    predictors = pd.read_csv(inputs / "predictors.tsv", sep="\t", keep_default_na=False)
    keys = ["sent_nr", "word_pos", "word"]
    readings = readings.merge(predictors[keys + ["surprisal"]], on=keys, how="left", validate="many_to_one")
    assert readings.surprisal.notna().all()
    sentences, partitions = split_sentences(readings)
    released = pd.read_csv(UCL / "output/sentence_splits.csv")
    np.testing.assert_array_equal(sentences, released.sent_nr)
    np.testing.assert_array_equal(partitions, released.iloc[:, 1:].values.T)

    counts = readings.groupby("sent_nr").agg(
        length=("word_pos", "nunique"), coverage=("subj_nr", "nunique"),
    ).reset_index()
    ordered = counts.sort_values(["length", "coverage", "sent_nr"]).sent_nr.to_numpy()
    rng = np.random.default_rng(2026112201)
    calibration = ordered[:360].reshape(72, 5)[np.arange(72), rng.integers(5, size=72)]
    first_half = rng.permutation(calibration)[:36]
    sample = readings.loc[readings.sent_nr.isin(calibration) & readings.subj_nr.isin(readers)
                          & readings.RT.gt(100) & readings.RT.lt(3000)].copy()
    sample["logtime"] = np.log(sample.RT)

    def median_log_time(frame):
        return frame.groupby("subj_nr").logtime.median().reindex(readers).to_numpy()

    speed = median_log_time(sample)
    word_counts = sample.groupby("subj_nr").size().reindex(readers).to_numpy()
    first = sample.sent_nr.isin(first_half)
    correlation = np.corrcoef(median_log_time(sample[first]), median_log_time(sample[~first]))[0, 1]
    retained = ~np.isin(sentences, calibration)
    profile, counts = build_profiles(readings, partitions[:, retained], sentences[retained], readers,
                                     mode="retained", transform="log")
    assert np.isfinite(profile).all() and (counts[..., 2] >= 100).all()
    description = dict(n_readers=len(readers), n_speed_sentences=len(calibration),
                       n_profile_sentences=int(retained.sum()), min_lag2_pairs=int(counts[..., 2].min()),
                       speed_words_per_reader=[int(word_counts.min()), float(np.median(word_counts)), int(word_counts.max())],
                       speed_half_r=float(correlation))
    return calibration, readers, profile, speed, description


def moment_bank(profile, speed, degree):
    """Per-reader products for the intercept, speed terms, and two half-specific profiles."""
    z = (speed - speed.mean()) / speed.std()
    nuisance = np.stack([np.ones(len(speed))] + [z**power for power in range(1, degree + 1)], axis=-1)
    nuisance = np.broadcast_to(nuisance, (*profile.shape[:2], *nuisance.shape))
    design = np.concatenate([nuisance, profile, profile[:, ::-1]], axis=-1)
    design = design.reshape(len(profile) * 2, len(speed), 5 + degree)
    # These invertible changes of units improve moment conditioning. Every
    # fitted coefficient and the target loss scale use training readers only.
    design[:, :, 1:] -= design[:, :1, 1:].copy()
    design[:, :, 1:] /= np.max(abs(design[:, :, 1:]), axis=1, keepdims=True)
    rows, columns = np.triu_indices(design.shape[-1])
    bank = (design[:, :, rows] * design[:, :, columns]).transpose(1, 0, 2).reshape(len(speed), -1)
    return bank, rows, columns


def scoring(weights, profile, degree, bank, rows, columns):
    draws, readers = weights.shape
    directions = 2 * len(profile)
    dimension = 5 + degree
    nuisance_dim = 1 + degree
    losses = np.zeros((draws, directions, 3))

    def matrix(flat):
        gram = np.zeros((draws, directions, dimension, dimension))
        entries = flat.reshape(draws, directions, -1)
        gram[:, :, rows, columns] = entries
        gram[:, :, columns, rows] = entries
        return gram

    total = weights @ bank
    for assignment in fold_ids(readers):
        for fold in range(5):
            test_moments = (weights * (assignment == fold)) @ bank
            test = matrix(test_moments)
            train = matrix(total - test_moments)
            n = train[..., 0, 0, None]
            target_variance = (train[..., -2:, -2:].diagonal(axis1=-2, axis2=-1) / n
                               - (train[..., 0, -2:] / n)**2)
            scale = np.ones((*n.shape[:2], dimension))
            scale[..., -2:] = np.sqrt(target_variance)
            train /= scale[..., None] * scale[..., None, :]
            test /= scale[..., None] * scale[..., None, :]

            # Remove fitted speed effects from both source and target. Rank one
            # restricts the residual timing profile, leaving speed free to predict both targets.
            zz = train[..., :nuisance_dim, :nuisance_dim]
            zx = train[..., :nuisance_dim, nuisance_dim:-2]
            zy = train[..., :nuisance_dim, -2:]
            inverse = np.linalg.pinv(zz, hermitian=True)
            speed_to_source = inverse @ zx
            speed_to_target = inverse @ zy
            xx = train[..., nuisance_dim:-2, nuisance_dim:-2] - zx.swapaxes(-2, -1) @ speed_to_source
            xy = train[..., nuisance_dim:-2, -2:] - zx.swapaxes(-2, -1) @ speed_to_target
            full = np.linalg.pinv(xx, hermitian=True) @ xy
            _, vectors = np.linalg.eigh(xy.swapaxes(-2, -1) @ full)
            direction = vectors[..., -1:]
            rank_one = full @ direction @ direction.swapaxes(-2, -1)
            for model, mapping in enumerate([np.zeros_like(full), rank_one, full]):
                coefficients = np.concatenate([speed_to_target - speed_to_source @ mapping, mapping], axis=-2)
                transpose = coefficients.swapaxes(-2, -1)
                squared_error = (test[..., -2:, -2:] - 2 * transpose @ test[..., :-2, -2:]
                                 + transpose @ test[..., :-2, :-2] @ coefficients)
                losses[..., model] += np.trace(squared_error, axis1=-2, axis2=-1)
    return losses.reshape(draws, len(profile), 2, 3).sum(axis=2)


def gain(model_loss, reference_loss):
    per_draw = np.median(1 - model_loss / reference_loss, axis=-1)
    lower, upper = np.quantile(per_draw[1:], [.025, .975])
    return dict(point=float(per_draw[0]), lo=float(lower), hi=float(upper))


def main():
    out = Path(os.environ["RESULT_DIR"]).resolve()
    out.mkdir(parents=True, exist_ok=True)
    calibration, readers, profile, speed, results = load_design()
    np.savez(out / "design.npz", cal=calibration, ids=readers, profiles=profile, median_log_speed=speed)
    n = len(readers)
    rng = np.random.default_rng(20261121)
    weights = np.vstack([np.ones(n), rng.multinomial(n, np.full(n, 1/n), size=499)])
    all_losses = []
    results["models"] = {}
    for degree in (0, 1, 2):
        bank, rows, columns = moment_bank(profile, speed, degree)
        losses = np.concatenate([
            scoring(batch, profile, degree, bank, rows, columns) for batch in np.array_split(weights, 20)
        ])
        all_losses.append(losses)
        results["models"][str(degree)] = dict(
            full_vs_rank1=gain(losses[:, :, 2], losses[:, :, 1]),
            full_vs_nuisance=gain(losses[:, :, 2], losses[:, :, 0]),
            speed_vs_mean=gain(losses[:, :, 0], all_losses[0][:, :, 0]),
            speedfull_vs_nospeedfull=gain(losses[:, :, 2], all_losses[0][:, :, 2]),
        )
        np.save(out / f"loss_deg{degree}.npy", losses)
    independent = rank_gain_ci(profile, n_boot=499)
    no_speed = all_losses[0]
    np.testing.assert_allclose(np.median(1 - no_speed[:, :, 2] / no_speed[:, :, 1], axis=1)[1:],
                               independent["rank_one"]["draws"], atol=1e-8)
    (out / "results.json").write_text(json.dumps(results, indent=2) + "\n")


if __name__ == "__main__":
    main()
