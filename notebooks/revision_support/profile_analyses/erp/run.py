"""Predict opposite-half ERP localization from a participant's three-category peak time."""
import json
import os
from pathlib import Path

import numpy as np
import pandas as pd

TABLES = {
    "rectified": "outputs/phase3/erp_phase3_resolution_subject_metrics.csv",
    "unrectified": "secondary_sensitivities/outputs/erp/erp_unrectified_resolution_subject_metrics.csv",
}


def read(path):
    frame = pd.read_csv(path, dtype={"resolution": str})
    rows = frame[(frame.split_role == "primary_locked") & (frame.resolution == "native")]
    table = rows.pivot(index="subject", columns="half", values=["peak_latency", "late_minus_early_mean"])
    peaks = table["peak_latency"][["A", "B"]].to_numpy()
    opposite = table["late_minus_early_mean"][["B", "A"]].to_numpy()
    assert peaks.shape == opposite.shape == (40, 2)
    assert np.all((peaks >= 300) & (peaks <= 500)) and np.isfinite(opposite).all()
    return peaks, opposite


def peak_codes(peaks, strips):
    # Three broad strips give chronological classes. Nine narrow strips put
    # the first, fourth, and seventh in one class and repeat for the other two.
    return np.minimum(((peaks - 300) * strips / 200).astype(int), strips - 1) % 3


def held_out_mse(codes, opposite, weights):
    """Each bootstrap fit excludes every copy of the person whose outcome it predicts."""
    by_direction = []
    for labels, target in zip(codes.T, opposite.T):
        training_count = weights.sum(axis=1, keepdims=True) - weights
        training_sum = (weights * target).sum(axis=1, keepdims=True) - weights * target
        training_mean = training_sum / training_count
        membership = labels[:, None] == np.arange(3)
        class_count = (weights @ membership)[:, labels] - weights
        class_sum = ((weights * target) @ membership)[:, labels] - weights * target
        # When the training data contain no examples in a class, predict the training mean.
        prediction = np.divide(class_sum, class_count, out=training_mean.copy(), where=class_count > 0)
        by_direction.append((weights * (prediction - target)**2).sum(axis=1) / weights.sum(axis=1))
    return np.stack(by_direction, axis=1)


def run(path):
    peaks, target = read(path)
    n = len(peaks)
    rng = np.random.default_rng(916230)
    weights = np.vstack((np.ones(n), rng.multinomial(n, np.ones(n) / n, size=5000)))
    results, losses = {}, {}
    for name, codes in [("mean_only", np.zeros_like(peaks, int)), ("contiguous", peak_codes(peaks, 3)),
                        ("mixed", peak_codes(peaks, 9))]:
        losses[name] = held_out_mse(codes, target, weights)
        if name != "mean_only":
            counts = np.array([np.bincount(labels, minlength=3) for labels in codes.T])
            chance = np.prod(counts / n, axis=0).sum()
            agreement = np.mean(codes[:, 0] == codes[:, 1])
            results[name] = {
                "category_counts_A_B": counts.tolist(),
                "kappa": (agreement - chance) / (1 - chance),
                "category_target_means_A_to_B_B_to_A": [
                    [float(values[labels == group].mean()) for group in range(3)]
                    for labels, values in zip(codes.T, target.T)
                ],
            }
    results["MSE_directions"] = {name: value[0].tolist() for name, value in losses.items()}
    for model, reference in [("contiguous", "mixed"), ("contiguous", "mean_only"), ("mixed", "mean_only")]:
        gains = 1 - losses[model].sum(axis=1) / losses[reference].sum(axis=1)
        results[f"gain_{model}_over_{reference}"] = [gains[0], *np.quantile(gains[1:], [.025, .975])]
    return results


if __name__ == "__main__":
    release = Path(os.environ["SEMANTIC_TIMING_RELEASE"]).resolve()
    out = Path(os.environ["RESULT_DIR"]).resolve()
    out.mkdir(parents=True, exist_ok=True)
    results = {name: run(release / table) for name, table in TABLES.items()}
    (out / "results.json").write_text(json.dumps(results, indent=2) + "\n")
