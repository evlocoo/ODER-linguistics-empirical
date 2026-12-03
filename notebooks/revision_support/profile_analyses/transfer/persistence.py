"""Assess whether each observed coordinate can use the same source-trained slope."""

import json
import os
from pathlib import Path

import numpy as np

from transfer import fit, load


def persistence_slopes(source, weights, scale):
    weights = weights / weights.sum()
    side_means = np.einsum("psni,n->psi", source, weights)
    centered = (source - side_means[:, :, None, :]) / scale
    cross = np.einsum("psni,psni,n->i", centered, centered[:, ::-1], weights)
    sums_of_squares = np.einsum("psni,psni,n->i", centered, centered, weights)
    # Both standardized coordinates have equal predictor sums of squares.
    # Consequently, their average slope is the least-squares common multiplier.
    return cross / sums_of_squares


def score(source, target, source_weights, target_weights):
    center, scale, full, rank_one = fit(source, source_weights)
    diagonal = persistence_slopes(source, source_weights, scale)
    models = [full, rank_one, np.eye(2), np.eye(2) * diagonal.mean(), np.diag(diagonal)]
    x = (target - center) / scale
    weights = target_weights / target_weights.sum()
    loss = []
    for model in models:
        error = x[:, ::-1] - x @ model
        loss.append(np.einsum("psni,psni,n->p", error, error, weights))
    loss = np.array(loss)
    return np.r_[
        np.median(1 - loss[0] / loss[2:], axis=1), np.median(1 - loss[3] / loss[1])
    ]


if __name__ == "__main__":
    source, target = load()
    n_source, n_target = source.shape[2], target.shape[2]
    source_weights, target_weights = np.ones(n_source), np.ones(n_target)
    _, scale, _, _ = fit(source, source_weights)
    common_shrinkage = persistence_slopes(source, source_weights, scale).mean()
    point = score(source, target, source_weights, target_weights)
    rng = np.random.default_rng(20261122)
    draws = []
    for _ in range(1999):
        source_counts = rng.multinomial(n_source, np.full(n_source, 1 / n_source))
        target_counts = rng.multinomial(n_target, np.full(n_target, 1 / n_target))
        draws.append(score(source, target, source_counts, target_counts))
    out = {
        "labels": [
            "full vs identity",
            "full vs common source shrinkage",
            "full vs diagonal source shrinkage",
            "common shrinkage vs rank one",
        ],
        "points": point.tolist(),
        "ci": np.quantile(draws, [0.025, 0.975], axis=0).tolist(),
        "common_shrinkage": float(common_shrinkage),
    }
    (Path(os.environ["RESULT_DIR"]) / "persistence.json").write_text(
        json.dumps(out, indent=2)
    )
    print(json.dumps(out))
