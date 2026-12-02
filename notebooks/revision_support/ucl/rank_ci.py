"""Reader-bootstrap intervals for held-out multivariate prediction of two shape coordinates.

The item partitions and reader cross-validation folds are fixed. Each bootstrap
draw uses one multinomial weight per reader for both fitting and held-out loss,
across every partition, direction, and repeat.
"""
import numpy as np


def _folds(n, repeats, folds):
    return np.stack([
        np.argsort(np.random.default_rng(130 + r).random(n)) % folds
        for r in range(repeats)
    ])


def _moment_bank(profiles):
    # Translating and scaling raw values here improves numerical conditioning.
    # Training means and SDs below restandardize every fold independently, so
    # this affine change of units cancels exactly from each fitted prediction.
    values = profiles.transpose(2, 0, 1, 3).reshape(profiles.shape[2], -1, 4)
    values = values - values[:1]
    scale = np.max(np.abs(values), axis=0)
    values = values / np.where(scale > 0, scale, 1)
    design = np.concatenate([np.ones_like(values[:, :, :1]), values], axis=-1)
    rows, cols = np.triu_indices(5)
    pairs = design[:, :, rows] * design[:, :, cols]
    return np.ascontiguousarray(pairs.reshape(profiles.shape[2], -1)), rows, cols


def _gram(packed, n_partitions, rows, cols):
    entries = packed.reshape(-1, n_partitions, len(rows))
    gram = np.empty((*entries.shape[:2], 5, 5))
    gram[..., rows, cols] = entries
    gram[..., cols, rows] = entries
    return gram


def _fit_score(train, test, distinct_train, n_partitions, rows, cols):
    tr = _gram(train, n_partitions, rows, cols)
    te = _gram(test, n_partitions, rows, cols)
    nt = tr[..., 0, 0]
    ne = te[..., 0, 0]
    # Test folds with zero reader weight contribute exactly zero loss.
    active = ne > 0
    weights = np.where(nt > 0, nt, 1)
    mean = tr[..., 0, 1:] / weights[..., None]
    product = mean[..., :, None] * mean[..., None, :]
    cov = tr[..., 1:, 1:] / weights[..., None, None] - product
    sd2 = np.diagonal(cov, axis1=-2, axis2=-1)
    valid = (distinct_train[:, None] >= 3) & (nt > 0) & (sd2 > 0).all(axis=-1)
    sd = np.sqrt(np.where(sd2 > 0, sd2, 1))
    denom = sd[..., :, None] * sd[..., None, :]
    cov = cov / denom
    cross = mean[..., :, None] * te[..., None, 0, 1:]
    test_scatter = (
        te[..., 1:, 1:] - cross - cross.swapaxes(-1, -2) + ne[..., None, None] * product
    ) / denom

    loss = np.zeros((*nt.shape, 3))
    # Both directions must be estimable; each fits its own rank-one projection.
    for left, right in ((slice(0, 2), slice(2, 4)), (slice(2, 4), slice(0, 2))):
        xx = cov[..., left, left]
        xy = cov[..., left, right]
        det = np.linalg.det(xx)
        identifiable = det > 1e-12
        valid &= identifiable
        safe_xx = np.where(identifiable[..., None, None], xx, np.eye(2))
        full = np.linalg.solve(safe_xx, xy)
        # Top output eigenvector of the weighted fitted standardized Y gives
        # optimal rank-one reduced-rank regression for the joint squared loss.
        explained = xy.swapaxes(-1, -2) @ full
        _, vec = np.linalg.eigh(explained)
        axis = vec[..., :, -1:]
        reduced = (full @ axis) @ axis.swapaxes(-1, -2)
        endpoint = np.zeros_like(full)
        endpoint[..., 0, :] = xy[..., 0, :]  # first standardized predictor has unit variance

        test_xx = test_scatter[..., left, left]
        test_xy = test_scatter[..., left, right]
        test_yy = np.trace(test_scatter[..., right, right], axis1=-2, axis2=-1)
        for i, coef in enumerate((full, reduced, endpoint)):
            linear = np.sum(coef * test_xy, axis=(-1, -2))
            quad = np.sum(coef * (test_xx @ coef), axis=(-1, -2))
            sse = test_yy - 2 * linear + quad
            # Negative epsilon errors are possible for an exact synthetic fit.
            sse = np.maximum(sse, 0)
            loss[..., i] += np.where(active, sse, 0)
    return loss, active & ~valid


def _weighted_gains(profiles, reader_weights, repeats, folds, chunk_size):
    n_partitions, _, n, _ = profiles.shape
    bank, rows, cols = _moment_bank(profiles)
    assignments = _folds(n, repeats, folds)
    # Fold-specific banks need only be materialized once across bootstrap chunks.
    held = [(np.flatnonzero(v == f), bank[v == f]) for v in assignments for f in range(folds)]
    parts, bad_fits = [], []
    for i in range(0, len(reader_weights), chunk_size):
        w = reader_weights[i:i + chunk_size]
        total = w @ bank
        n_unique = np.count_nonzero(w, axis=1)
        losses = np.zeros((len(w), n_partitions, 3))
        failures = np.zeros((len(w), n_partitions), dtype=int)
        for indices, held_bank in held:
            test_w = w[:, indices]
            test = test_w @ held_bank
            distinct_train = n_unique - np.count_nonzero(test_w, axis=1)
            ls, invalid = _fit_score(total - test, test, distinct_train, n_partitions, rows, cols)
            losses += ls
            failures += invalid
        numer = losses[..., :1]
        denom = losses[..., 1:]
        ratio = np.divide(numer, denom, out=np.full_like(denom, np.nan), where=denom > 0)
        gains = 1.0 - ratio
        gains[failures > 0] = np.nan
        parts.append(gains)
        bad_fits.append(failures)
    return np.concatenate(parts), np.concatenate(bad_fits)


def rank_gain_ci(profiles, *, n_boot=499, seed=20261121, repeats=5, folds=5, chunk_size=64):
    """Return bootstrap refits for median partition-level relative held-out SSE gain.

    profiles: finite array (partitions, 2 item halves, readers, 2 coordinates).
    Coordinate zero is the fixed endpoint predictor. The rank-one comparator
    learns both input and output directions. The endpoint comparator predicts
    both output coordinates from coordinate zero alone.

    The point and each draw pool squared losses over all held-out folds, both
    directions, and repeats *within each partition* before computing relative
    gain, then take the median of partition gains. No failing partition is
    silently discarded. A draw with an unidentified required fit or zero
    comparator SSE has a NaN gain; percentile intervals use only valid draws
    and explicitly report the number discarded.
    """
    x = np.asarray(profiles, dtype=np.float64)
    if x.ndim != 4 or x.shape[1] != 2 or x.shape[-1] != 2 or x.shape[0] < 1:
        raise ValueError("Expected profiles of shape (partitions, 2 halves, readers, 2 coordinates)")
    if not np.isfinite(x).all():
        raise ValueError("Nonfinite profiles; select an aligned complete-reader cohort explicitly")
    n = x.shape[2]
    if not 2 <= folds <= n or repeats < 1 or n_boot < 1 or chunk_size < 1:
        raise ValueError("Require 2 <= folds <= readers, and positive repeats, n_boot, chunk_size")
    rng = np.random.default_rng(seed)
    w = rng.multinomial(n, np.full(n, 1/n), size=n_boot)
    w = np.vstack([np.ones(n), w])
    partition, failures = _weighted_gains(x, w, repeats, folds, chunk_size)
    med = np.median(partition, axis=1)
    result = dict(n_readers=n, n_partitions=x.shape[0], n_boot=n_boot, seed=seed,
                  repeats=repeats, folds=folds, invalid_fit_counts_by_draw_partition=failures)
    for i, label in enumerate(("rank_one", "endpoint")):
        draws = med[1:, i]
        ok = np.isfinite(draws)
        result[label] = dict(point=med[0, i], draws=draws, point_partition_gains=partition[0, :, i],
                             ci95=np.quantile(draws[ok], [.025, .975]) if ok.any() else np.full(2, np.nan),
                             invalid_draw_mask=~ok, invalid_draw_count=int((~ok).sum()))
    return result
