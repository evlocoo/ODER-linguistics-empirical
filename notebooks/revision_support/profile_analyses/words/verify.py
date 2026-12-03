"""Check fitted rank-one models against a dense-angle search on two training folds."""
import os
from pathlib import Path

import numpy as np

from words import solve

moments = np.load(Path(os.environ["RESULT_DIR"]) / "moments.npz")
for rotation, fold in [(0, 0), (2, 4)]:
    training = moments["tr"][rotation, moments["folds"] != fold].sum(axis=0)
    coefficients = solve(training)
    gram, cross = training[:-1, :-1], training[:-1, -1]
    common = len(cross) - 6
    np.testing.assert_allclose(coefficients[:-1, 2], np.linalg.solve(gram, cross), atol=1e-8)
    np.testing.assert_allclose(coefficients[:common, 0], np.linalg.solve(gram[:common, :common], cross[:common]), atol=1e-8)
    optimized = coefficients[:, 1] @ training @ coefficients[:, 1]
    best = np.inf
    for angle in np.linspace(0, np.pi, 2000, endpoint=False):
        projection = np.zeros((len(cross), common + 3))
        projection[:common, :common] = np.eye(common)
        projection[common:common+3, common:] = np.eye(3) * np.cos(angle)
        projection[common+3:, common:] = np.eye(3) * np.sin(angle)
        estimate = projection @ np.linalg.solve(projection.T @ gram @ projection, projection.T @ cross)
        residual = np.r_[estimate, -1]
        best = min(best, residual @ training @ residual)
    assert optimized <= best + 1e-8 and best - optimized < 1e-3
    print(f"Rotation {rotation}, fold {fold}: optimized and grid-search losses {optimized:.8f}, {best:.8f}")
