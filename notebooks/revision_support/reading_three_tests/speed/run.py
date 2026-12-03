"""Held-out profile prediction from speed, displacement, and curvature. Requires NumPy."""
from pathlib import Path
import argparse
import hashlib
import json

import numpy as np

MODELS = ("mean", "speed", "speed_D", "speed_C", "speed_DC", "speed_rank1")
INPUTS = ((0,), (0, 1), (0, 1, 2), (0, 1, 3), (0, 1, 2, 3))
TARGETS = ("joint", "D", "C")
PAIRS = (("speed_DC", "speed_D"), ("speed_DC", "speed_C"),
         ("speed_D", "speed"), ("speed_C", "speed"), ("speed_DC", "speed"),
         ("speed_DC", "speed_rank1"), ("speed", "mean"))
SPOT_CHECK = ((0, 0), (0, 15), (33, 5), (151, 7), (298, 1), (420, 12))
DESIGN_HASH = "9e222fb1022eb8190f12894d5fc5a1ab33ee2697c21d24fa07dbfbac3a375f8a"


def reader_folds(n):
    return [np.argsort(np.random.default_rng(seed).random(n)) % 5 for seed in range(130, 135)]


def prepare(profile, speed):
    """Intercept, speed, D and C in each half followed by both opposite-half targets."""
    nuisance = np.stack([np.ones(len(speed)), speed], axis=1)
    nuisance = np.broadcast_to(nuisance, (*profile.shape[:2], *nuisance.shape))
    design = np.concatenate([nuisance, profile, profile[:, ::-1]], axis=-1)
    design = design.reshape(-1, len(speed), 6)
    # Affine transformations are absorbed by the intercept. Improve conditioning of
    # the moment calculations; the target loss scales below use only training rows.
    design[..., 1:] -= design[:, :1, 1:].copy()
    design[..., 1:] /= np.max(abs(design[..., 1:]), axis=1, keepdims=True)
    return np.einsum("pni,pnj->npij", design, design).reshape(len(speed), -1)


def moment_loss(bank, weights, n_parts):
    draws, n_readers = weights.shape
    losses = np.zeros((draws, 2*n_parts, len(MODELS), 2))
    total = (weights @ bank).reshape(draws, 2*n_parts, 6, 6)
    for assignment in reader_folds(n_readers):
        for fold in range(5):
            test = ((weights * (assignment == fold)) @ bank).reshape(total.shape)
            train = total - test
            n = train[..., 0, 0, None]
            train_var = train.diagonal(axis1=-2, axis2=-1)[..., -2:] / n - (train[..., 0, -2:] / n)**2
            if np.any(train_var <= 0):
                raise ValueError("Degenerate training target")
            scale = np.ones((*n.shape[:-1], 6))
            scale[..., -2:] = np.sqrt(train_var)
            scale = scale[..., :, None] * scale[..., None, :]
            train = train / scale
            test = test / scale
            fitted = []
            for columns in INPUTS:
                xx = train[..., columns, :][..., columns]
                xy = train[..., columns, -2:]
                b = np.zeros((*n.shape[:-1], 4, 2))
                b[..., columns, :] = np.linalg.solve(xx, xy)
                fitted.append(b)
            # Optimize rank one after partialling speed out of input and target.
            zx = train[..., :2, 2:4]
            speed_to_x = np.linalg.solve(train[..., :2, :2], zx)
            residual_xy = train[..., 2:4, -2:] - np.swapaxes(zx, -1, -2) @ fitted[1][..., :2, :]
            full = fitted[4][..., 2:, :]
            _, v = np.linalg.eigh(np.swapaxes(residual_xy, -1, -2) @ full)
            direction = v[..., -1:]
            rank = full @ direction @ np.swapaxes(direction, -1, -2)
            fitted.append(np.concatenate([fitted[1][..., :2, :] - speed_to_x @ rank, rank], axis=-2))
            for k, b in enumerate(fitted):
                cross = test[..., :4, -2:]
                mse = (test[..., -2:, -2:] - 2 * np.swapaxes(b, -1, -2) @ cross
                       + np.swapaxes(b, -1, -2) @ test[..., :4, :4] @ b)
                losses[..., k, :] += mse.diagonal(axis1=-2, axis2=-1)
    return losses.reshape(draws, n_parts, 2, len(MODELS), 2).sum(axis=2)


def direct_loss(profile, speed, weight):
    """Independent raw-row refit and prediction; return each model's two target SSEs."""
    losses = np.zeros((len(MODELS), 2))
    for assignment in reader_folds(len(weight)):
        for fold in range(5):
            train = np.repeat(np.flatnonzero(assignment != fold), weight[assignment != fold])
            test = np.repeat(np.flatnonzero(assignment == fold), weight[assignment == fold])
            for half in (0, 1):
                x, y = profile[half], profile[1-half]
                y = (y - y[train].mean(0)) / y[train].std(0)
                nuisance = np.stack([np.ones(len(speed)), speed - speed[train].mean()], axis=1)
                design = np.column_stack([nuisance, x])
                for k, columns in enumerate(INPUTS):
                    xx = design[:, columns]
                    coeff = np.linalg.lstsq(xx[train], y[train], rcond=None)[0]
                    losses[k] += ((y[test] - xx[test] @ coeff)**2).sum(0)
                xr = x - nuisance @ np.linalg.lstsq(nuisance[train], x[train], rcond=None)[0]
                yr = y - nuisance @ np.linalg.lstsq(nuisance[train], y[train], rcond=None)[0]
                full = np.linalg.lstsq(xr[train], yr[train], rcond=None)[0]
                _, _, vt = np.linalg.svd(xr[train] @ full, full_matrices=False)
                residual = yr[test] - xr[test] @ full @ vt[:1].T @ vt[:1]
                losses[-1] += (residual**2).sum(0)
    return losses


def interval(draws):
    limits = np.quantile(draws[1:], [.025, .975])
    return [float(draws[0]), *limits.tolist()]


def analyze(design_file):
    if hashlib.sha256(design_file.read_bytes()).hexdigest() != DESIGN_HASH:
        raise ValueError("Input does not match the frozen speed design.")
    with np.load(design_file) as archive:
        profile, speed = archive["profiles"], archive["median_log_speed"]
        if profile.shape != (16, 2, 54, 2) or len(np.unique(archive["cal"])) != 72:
            raise ValueError("Unexpected design")
    n = len(speed)
    weights = np.vstack([np.ones(n, int), np.random.default_rng(20261121).multinomial(n, np.full(n, 1/n), size=499)])
    bank = prepare(profile, speed)
    losses = np.concatenate([moment_loss(bank, w, len(profile)) for w in np.array_split(weights, 20)])
    check_error = []
    for draw, part in SPOT_CHECK:
        direct = direct_loss(profile[part], speed, weights[draw])
        delta = abs(losses[draw, part] - direct)
        np.testing.assert_allclose(losses[draw, part], direct, rtol=1e-9, atol=1e-7)
        check_error.append(float(delta.max()))
    complete = np.concatenate([losses.sum(axis=-1, keepdims=True), losses], axis=-1)
    comparisons, draws = {}, {}
    for model, reference in PAIRS:
        name = model + "_vs_" + reference
        values = 100 * np.median(1 - complete[:, :, MODELS.index(model)] /
                                 complete[:, :, MODELS.index(reference)], axis=1)
        draws[name] = values
        comparisons[name] = {t: interval(values[:, i]) for i, t in enumerate(TARGETS)}
    # Original released joint outcomes, point/limits in percent.
    for key, expected in {
        "speed_DC_vs_speed": [27.4291996052844, 4.830320674776115, 36.66409871452408],
        "speed_DC_vs_speed_rank1": [10.549742781034338, -1.2462556535370472, 20.906323595479906],
    }.items():
        np.testing.assert_allclose(comparisons[key]["joint"], expected, rtol=1e-8, atol=1e-7)
    contrast = draws["speed_D_vs_speed"] - draws["speed_C_vs_speed"]
    speed_effect = draws["speed_vs_mean"]
    return {
        "units": "Percent reduction in SSE; signed differences in percentage points. Entries: point, 2.5th, 97.5th percentiles.",
        "n_readers": n, "calibration_sentences": 72, "profile_sentences": 289, "partitions": len(profile),
        "bootstrap_refits": 499, "relative_gains": comparisons,
        "D_input_minus_C_input_gain_over_speed_pp": {t: interval(contrast[:, i]) for i, t in enumerate(TARGETS)},
        "speed_gain_over_mean_D_target_minus_C_target_pp": interval(speed_effect[:, 1] - speed_effect[:, 2]),
        "held_out_SSE_by_partition": {
            "units": "Point-sample SSE in training-fold target-SD units squared, summed over readers, folds, repeats and both directions.",
            "partition_order": list(range(16)),
            "targets": list(TARGETS),
            "models": {m: complete[0, :, i, :].tolist() for i, m in enumerate(MODELS)},
        },
        "checks": {"direct_refits": list(SPOT_CHECK), "max_absolute_coordinate_SSE_error": max(check_error),
                   "original_joint_results": "matched points and both interval endpoints"},
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--design", type=Path, default=Path(__file__).with_name("design.npz"))
    parser.add_argument("--out", type=Path, default=Path(__file__).with_name("results.json"))
    args = parser.parse_args()
    result = analyze(args.design)
    args.out.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))
