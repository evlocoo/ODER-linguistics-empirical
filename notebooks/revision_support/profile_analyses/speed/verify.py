"""Check speed-adjusted predictive losses using weighted least squares on individual profiles."""
import os
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(os.environ["UCL_WORK"]).resolve()))
from models import fold_ids


def direct_loss(profile, speed, weights, degree):
    losses = np.zeros(3)
    for split in fold_ids(len(speed)):
        for fold in range(5):
            train = np.repeat(np.where(split != fold)[0], weights[split != fold].astype(int))
            test = np.repeat(np.where(split == fold)[0], weights[split == fold].astype(int))
            if not len(test):
                continue
            z = speed - speed[train].mean()
            nuisance = np.stack([np.ones(len(speed)), z, z**2], axis=1)[:, :degree + 1]
            for half in (0, 1):
                x, y = profile[half], profile[1-half]
                y = (y - y[train].mean(axis=0)) / y[train].std(axis=0)
                x_fit = np.linalg.lstsq(nuisance[train], x[train], rcond=None)[0]
                y_fit = np.linalg.lstsq(nuisance[train], y[train], rcond=None)[0]
                xr, yr = x - nuisance @ x_fit, y - nuisance @ y_fit
                full = np.linalg.lstsq(xr[train], yr[train], rcond=None)[0]
                _, _, vectors = np.linalg.svd(xr[train] @ full, full_matrices=False)
                full_prediction = xr[test] @ full
                prediction = np.stack([np.zeros_like(yr[test]), full_prediction @ vectors[:1].T @ vectors[:1],
                                       full_prediction])
                losses += ((prediction - yr[test])**2).sum(axis=(1, 2))
    return losses


out = Path(os.environ["RESULT_DIR"])
inputs = np.load(out / "design.npz")
profile, speed = inputs["profiles"], inputs["median_log_speed"]
n = len(speed)
weights = np.vstack([np.ones(n), np.random.default_rng(20261121).multinomial(n, np.full(n, 1/n), size=499)])
for degree in (1, 2):
    saved = np.load(out / f"loss_deg{degree}.npy")
    max_error = 0.
    for draw, partition in [(0, 0), (0, 15), (33, 5), (151, 7), (298, 1), (420, 12)]:
        direct = direct_loss(profile[partition], speed, weights[draw], degree)
        np.testing.assert_allclose(saved[draw, partition], direct, atol=1e-7)
        max_error = max(max_error, np.max(abs(saved[draw, partition] - direct)))
    print(f"Speed degree {degree}: maximum discrepancy in held-out squared error = {max_error:.3g}")
