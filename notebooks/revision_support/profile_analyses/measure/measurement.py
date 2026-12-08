"""Recompute three-position allocation and participant-pairing measurements."""

import json
import os
from pathlib import Path
import sys

import numpy as np
import pandas as pd


def restricted_allocation(profiles, weights, operators):
    """Retain both peak-lag pairs for each reading-time transform."""
    timing, allocation = operators(profiles, "allocation")
    # Dimensions: story split, transformation, operator pair, half, reader.
    x = timing[:, :, :2].reshape(-1, profiles.shape[-2]).astype(float)
    y = allocation[:, :, :2, ::-1].reshape(x.shape).astype(float)
    x -= x.mean(axis=1, keepdims=True)
    y -= y.mean(axis=1, keepdims=True)
    x /= np.linalg.norm(x, axis=1, keepdims=True)
    y /= np.linalg.norm(y, axis=1, keepdims=True)

    def aggregate(w):
        w = w.T / w.sum(axis=1)
        xm, ym = x @ w, y @ w
        cov = (x * y) @ w - xm * ym
        varx, vary = (x * x) @ w - xm**2, (y * y) @ w - ym**2
        r = cov / np.sqrt(varx * vary)
        both = np.arctanh(np.clip(r, -1 + 1e-13, 1 - 1e-13)).reshape(-1, 2, w.shape[1])
        return np.tanh(np.median(both.mean(axis=1), axis=0))

    estimates = np.concatenate([aggregate(chunk) for chunk in np.array_split(weights, 20)])
    return {
        "r": float(aggregate(np.ones((1, x.shape[1])))[0]),
        "ci95": np.quantile(estimates, [.025, .975]).tolist(),
    }


def reading(release, checks):
    profiles, w, readers = checks.published_profiles(release)
    signed, boot_signed = checks.family_stats(profiles, "allocation", w, permutation=False)
    clipped, boot_clipped = checks.family_stats(
        np.maximum(profiles, 0), "allocation", w, permutation=False
    )
    first, middle, last = np.moveaxis(profiles, -1, 0)
    trend = (last - first) / 2
    middle_deviation = middle - (first + last) / 2
    allocation = (middle + last) / 2 - first
    np.testing.assert_allclose(allocation, 1.5 * trend + 0.5 * middle_deviation, atol=1e-12)
    return {
        "readers": len(readers),
        "story_splits": profiles.shape[0],
        "reader_bootstraps": len(w),
        "signed": signed,
        "clipped": clipped,
        "clipped_minus_signed_r": clipped["r"] - signed["r"],
        "clipped_minus_signed_ci95": np.quantile(boot_clipped - boot_signed, [.025, .975]).tolist(),
        "restricted_peak_pairs": restricted_allocation(profiles, w, checks.operators),
        "allocation_identity": "A = 1.5 G + 0.5 [b1 - (b0 + b2)/2], where G = (b2 - b0)/2",
    }


def symmetric_fisher_z(half_a, half_b):
    """Average directional Pearson correlations on Fisher's z scale.

    The final two dimensions are participant and measure (peak time, late-minus-early
    mean); any leading dimensions index paired resamples of participants.
    """
    a = half_a - half_a.mean(axis=-2, keepdims=True)
    b = half_b - half_b.mean(axis=-2, keepdims=True)
    a /= np.linalg.norm(a, axis=-2, keepdims=True)
    b /= np.linalg.norm(b, axis=-2, keepdims=True)
    directional = (a * b[..., ::-1]).sum(axis=-2)
    return np.arctanh(directional).mean(axis=-1)


def neural(release):
    phase = release / "outputs" / "phase3"
    measures = pd.read_csv(phase / "erp_phase3_resolution_subject_metrics.csv")
    measures = measures.loc[measures.split_role == "primary_locked"].set_index(
        ["resolution", "half", "subject"]
    ).sort_index()
    columns = ["peak_latency", "late_minus_early_mean"]
    subjects = measures.loc[("native", "A"), columns].index.sort_values()
    mapping = pd.read_csv(phase / "erp_phase3_permutation_subject_mappings.csv")
    first = mapping.loc[mapping.iteration == 0].set_index("target_subject").loc[subjects]
    perm = subjects.get_indexer(first.localization_source_subject)
    np.testing.assert_array_equal(np.sort(perm), np.arange(len(subjects)))
    bootstrap = pd.read_csv(phase / "erp_phase3_bootstrap_subject_draws.csv")
    draws = bootstrap.pivot(index="iteration", columns="draw_position", values="subject")
    samples = subjects.get_indexer(draws.to_numpy().ravel()).reshape(draws.shape)
    if (samples < 0).any() or samples.shape[1] != len(subjects):
        raise ValueError("The bootstrap and measurements contain different participant sets.")

    def halves(resolution):
        return [
            measures.loc[(resolution, h), columns].loc[subjects].to_numpy(dtype=float)
            for h in ("A", "B")
        ]

    a, b = halves("native")
    a3, b3 = halves("3")
    # A bijection of complete B records preserves each half's pooled waveform at
    # every time point. Check that it also preserves these extracted feature means.
    np.testing.assert_allclose(b.mean(axis=0), b[perm].mean(axis=0))
    z_native, z_three = symmetric_fisher_z(a, b), symmetric_fisher_z(a3, b3)
    diff = symmetric_fisher_z(a[samples], b[samples]) - symmetric_fisher_z(a3[samples], b3[samples])
    return {
        "participants": len(subjects),
        "bootstrap_draws": len(samples),
        "native_r": float(np.tanh(z_native)),
        "first_intact_B_permutation_r": float(np.tanh(symmetric_fisher_z(a, b[perm]))),
        "permutation_iteration": 0,
        "three_waveform_bins_r": float(np.tanh(z_three)),
        "native_minus_three_fisher_z": float(z_native - z_three),
        "native_minus_three_fisher_z_ci95": np.quantile(diff, [.025, .975]).tolist(),
    }


if __name__ == "__main__":
    release = Path(os.environ["SEMANTIC_TIMING_RELEASE"])
    sys.path.insert(0, os.environ["OPERATOR_CHECKS"])
    import checks

    result = {"reading": reading(release, checks), "erp": neural(release)}
    output = Path(os.environ["RESULT_DIR"]) / "results.json"
    output.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
