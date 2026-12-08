"""Reader-held-out prediction of two profile contrasts, using NumPy only.

Input profiles have axes (partition, story half, reader, coordinate). Coordinate
zero is the declared early–late displacement and coordinate one is curvature.
Provide finite *unstandardized* contrasts. Training-only mean and population
standard deviation determine both the predictor scaling and the loss units in
each direction, fold and partition. No information is shared between partitions.
"""
import numpy as np

MODEL_NAMES = ("rank1", "bend", "endpoint", "full")
SEEDS = tuple(range(130, 135))
N_FOLDS = 5
ANGLES = np.arange(24) * np.pi / 24
_DIRECTIONS = np.stack([np.cos(ANGLES), np.sin(ANGLES)], axis=1)


def fold_ids(n):
    """Return fixed balanced folds, shape (5, n), using the prior shuffle rule.

    All partitions and both fitting directions use exactly the same reader
    assignments. The caller must preserve its declared reader ordering.
    """
    if n < N_FOLDS:
        raise ValueError("At least five readers are required.")
    return np.stack([
        np.argsort(np.random.default_rng(seed).random(n)) % N_FOLDS
        for seed in SEEDS
    ])


def _weights(weights, n):
    if weights is None:
        return np.ones(n)
    w = np.asarray(weights, dtype=float)
    if w.shape != (n,) or not np.isfinite(w).all() or np.any(w < 0) or w.sum() <= 0:
        raise ValueError("Reader weights must be finite, nonnegative and have positive total.")
    return w


def _scale(values, w):
    """Weighted population moments over training readers for each partition."""
    mean = np.sum(values * w[:, None], axis=1, keepdims=True) / w.sum()
    centered = values - mean
    sd = np.sqrt(np.sum(centered ** 2 * w[:, None], axis=1, keepdims=True) / w.sum())
    if np.any(np.ptp(values, axis=1) == 0) or np.any(sd == 0) or not np.isfinite(sd).all():
        raise ValueError("Training coordinate has zero or nonfinite scale.")
    return centered / sd, mean, sd


def _coef(x, y, w):
    """Weighted centered least squares. Final axes are reader, coordinate."""
    gram = x.swapaxes(-2, -1) @ (w[:, None] * x)
    cross = x.swapaxes(-2, -1) @ (w[:, None] * y)
    # Each design contains exactly two predictors; support collinear designs.
    return np.linalg.pinv(gram, rcond=1e-12, hermitian=True) @ cross


def _median(values, w):
    """Weighted median with midpoint on a half-mass boundary.

    For integer bootstrap multiplicities this is the ordinary median of the
    physically repeated training rows.
    """
    if np.all(w == w[0]):
        return np.median(values, axis=-1, keepdims=True)
    order = np.argsort(values, axis=-1)
    cumulative = np.cumsum(w[order], axis=-1)
    half = w.sum() / 2
    lo = (cumulative < half).sum(axis=-1, keepdims=True)
    hi = (cumulative <= half).sum(axis=-1, keepdims=True)
    ordered = np.take_along_axis(values, order, axis=-1)
    return (np.take_along_axis(ordered, lo, axis=-1) +
            np.take_along_axis(ordered, hi, axis=-1)) / 2


def _predict(x, y, xt, w):
    """Batched fit over independent partitions. Input arrays have three axes."""
    keep = w > 0
    if keep.sum() < 2:
        raise ValueError("At least two positive-weight training readers are required.")
    w = w[keep]
    x, xm, xs = _scale(x[:, keep], w)
    y, ym, ys = _scale(y[:, keep], w)
    xt = (xt - xm) / xs

    # Best rank-one coefficient in the weighted response prediction norm:
    # project full OLS fits onto their first weighted right singular vector.
    coef = _coef(x, y, w)
    fitted = x @ coef
    full = xt @ coef
    fitted_scatter = fitted.swapaxes(-2, -1) @ (w[:, None] * fitted)
    _, vectors = np.linalg.eigh(fitted_scatter)
    axis = vectors[..., -1:]
    rank1 = full @ axis @ axis.swapaxes(-2, -1)

    x0 = x[..., :1]
    endpoint_coef = (x0.swapaxes(-2, -1) @ (w[:, None] * y)) / (
        x0.swapaxes(-2, -1) @ (w[:, None] * x0))
    endpoint = xt[..., :1] @ endpoint_coef

    # A scalar projection with two unrestricted response slopes, one on each
    # side of its training median. Its direction and hinge never see test data.
    z = (x @ _DIRECTIONS.T).swapaxes(-2, -1)
    zt = (xt @ _DIRECTIONS.T).swapaxes(-2, -1)
    cut = _median(z, w)
    phi = np.stack((z, np.maximum(z - cut, 0)), axis=-1)
    phi_mean = (w[:, None] * phi).sum(axis=-2, keepdims=True) / w.sum()
    phi -= phi_mean
    cfg = _coef(phi, y[:, None], w)
    residual = phi @ cfg - y[:, None]
    sse = (residual ** 2 * w[:, None]).sum(axis=(-2, -1))
    chosen = sse.argmin(axis=1)
    test_basis = np.stack((zt, np.maximum(zt - cut, 0)), axis=-1) - phi_mean
    rows = np.arange(len(x))
    bend = test_basis[rows, chosen] @ cfg[rows, chosen]

    return np.stack((rank1, bend, endpoint, full), axis=-2), ym, ys


def fit_predict(x_train, y_train, x_test, reader_weights=None):
    """Fit one fold and predict without receiving any held-out outcomes.

    Inputs are (readers, 2). Returns (predictions, target_mean, target_sd).
    Predictions have shape (test readers, 4 models, 2 responses) and are in
    training-standardized target units. The last two outputs each have shape
    (2,), allowing a caller to standardize test targets or restore raw units.
    """
    x, y, xt = [np.asarray(a, dtype=float) for a in (x_train, y_train, x_test)]
    if x.ndim != 2 or x.shape[1] != 2 or y.shape != x.shape or xt.ndim != 2 or xt.shape[1] != 2:
        raise ValueError("Expected matched (training readers, 2) and (test readers, 2) arrays.")
    if any(not np.isfinite(a).all() for a in (x, y, xt)):
        raise ValueError("Model coordinates must be finite.")
    pred, mean, sd = _predict(x[None], y[None], xt[None], _weights(reader_weights, len(x)))
    return pred[0], mean[0, 0], sd[0, 0]


def prediction_errors(profiles, reader_weights=None):
    """Return unweighted prediction SSE for each (partition, reader, model).

    Each entry sums two target coordinates, two cross-half directions and
    five out-of-fold predictions (seeds 130..134). Reader weights refit all
    models, fold standardizers and training medians with the original reader
    folds fixed. For a participant bootstrap, weight these output losses by
    the same multiplicities exactly once when scoring, e.g.
    (loss * w[None, :, None]).sum(axis=1). Zero-weight readers may still have
    predictions, but contribute nothing to a weighted bootstrap score.
    Raises ValueError for a nonfinite profile or undefined training scale.
    """
    p = np.asarray(profiles, dtype=float)
    if p.ndim != 4 or p.shape[0] == 0 or p.shape[1] != 2 or p.shape[3] != 2 or not np.isfinite(p).all():
        raise ValueError("Expected finite profiles with shape (partitions, 2, readers, 2).")
    n = p.shape[2]
    w = _weights(reader_weights, n)
    loss = np.zeros((len(p), n, len(MODEL_NAMES)))
    for folds in fold_ids(n):
        for fold in range(N_FOLDS):
            test = folds == fold
            train = ~test
            for side in range(2):
                source = p[:, side]
                target = p[:, 1 - side]
                pred, mean, sd = _predict(source[:, train], target[:, train], source[:, test], w[train])
                truth = (target[:, test] - mean) / sd
                loss[:, test] += ((pred - truth[:, :, None]) ** 2).sum(axis=-1)
    return loss
