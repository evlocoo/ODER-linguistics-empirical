"""Synthetic-only verification. Run python verify_models.py."""
import numpy as np
from models import MODEL_NAMES, fit_predict, fold_ids, prediction_errors


def check():
    rng = np.random.default_rng(3711)
    n = 41
    x = rng.normal(size=(n, 2))
    xt = rng.normal(size=(13, 2))
    y = x @ np.array([[2.0, 0.5], [-0.6, 2.3]]) + np.array([12.0, -3.0])
    p = np.stack((x, y))[None]
    loss = prediction_errors(p)
    assert MODEL_NAMES == ("rank1", "bend", "endpoint", "full")
    assert loss.shape == (1, n, 4)
    assert loss[0, :, 3].max() < 1e-20
    assert np.min(loss[0, :, :3].sum(axis=0)) > 0.1
    assert np.allclose(loss, prediction_errors(p[:, ::-1]))
    assert np.allclose(loss, prediction_errors(p, np.ones(n)))
    assert np.allclose(prediction_errors(np.concatenate((p, p))), np.repeat(loss, 2, axis=0))
    labels = fold_ids(n)
    assert labels.shape == (5, n)
    assert all(np.ptp(np.bincount(row, minlength=5)) <= 1 for row in labels)
    assert len(np.unique(labels, axis=0)) == len(labels)

    # Independent least-squares calculation, including an intercept.
    noisy = y + rng.normal(size=y.shape)
    preds, mu, sd = fit_predict(x, noisy, xt)
    X = np.column_stack((np.ones(n), x))
    Z = np.column_stack((np.ones(len(xt)), xt))
    truth_full = Z @ np.linalg.lstsq(X, noisy, rcond=None)[0]
    assert np.allclose(preds[:, 3], (truth_full - mu) / sd)
    X0, Z0 = X[:, :2], Z[:, :2]
    truth_endpoint = Z0 @ np.linalg.lstsq(X0, noisy, rcond=None)[0]
    assert np.allclose(preds[:, 2], (truth_endpoint - mu) / sd)
    # Reduced-rank solution derived using a direct SVD, without Gram matrices.
    std_x = (x - x.mean(0)) / x.std(0)
    std_y = (noisy - noisy.mean(0)) / noisy.std(0)
    direct_coef = np.linalg.lstsq(std_x, std_y, rcond=None)[0]
    _, _, vt = np.linalg.svd(std_x @ direct_coef, full_matrices=False)
    direction = vt[0:1]
    assert np.allclose(preds[:, 0], preds[:, 3] @ direction.T @ direction)

    # The median hinge is exactly representable, predicts both outputs and
    # improves over every linear model for this nonlinear synthetic outcome.
    knee = np.median(x[:, 0])
    hinge = lambda a: np.column_stack((a, np.maximum(0, a - knee)))
    bent, cm, cs = fit_predict(x, hinge(x[:, 0]), xt)
    expected = (hinge(xt[:, 0]) - cm) / cs
    assert np.max(np.abs(bent[:, 1] - expected)) < 1e-10
    assert np.max(np.abs(bent[:, 3] - expected)) > 0.01

    # An integer-weight fit must agree with literally replicated training
    # readers, including zero-weight omissions and an even/odd median.
    for last in (1, 2):
        w = rng.integers(0, 4, size=n)
        w[-1] = last
        indices = np.repeat(np.arange(n), w)
        weighted = fit_predict(x, noisy, xt, w)
        expanded = fit_predict(x[indices], noisy[indices], xt)
        for a, b in zip(weighted, expanded):
            assert np.allclose(a, b, atol=1e-10)
        assert np.allclose(weighted[1], np.average(noisy, weights=w, axis=0))

    # Independently reassemble weighted losses over fixed folds, both
    # directions, and each held-out reader; weights act only on training.
    p_noisy = np.stack((x, noisy))[None]
    w = rng.integers(0, 4, size=n)
    errors = prediction_errors(p_noisy, w)
    direct = np.zeros_like(errors)
    for folds in labels:
        for f in range(5):
            test = folds == f
            expanded = np.repeat(np.flatnonzero(~test), w[~test])
            for src, dst in ((x, noisy), (noisy, x)):
                predicted, cm, cs = fit_predict(src[expanded], dst[expanded], src[test])
                observed = (dst[test] - cm) / cs
                direct[0, test] += ((predicted - observed[:, None]) ** 2).sum(axis=2)
    assert np.allclose(errors, direct, atol=1e-9)

    # Near-perfect univariate source geometry must still produce finite fits.
    singular = np.repeat(x[:, :1], 2, axis=1)
    assert np.isfinite(fit_predict(singular, noisy, xt)[0]).all()
    try:
        fit_predict(np.column_stack((x[:, 0], np.full(n, 0.1))), noisy, xt)
    except ValueError:
        pass
    else:
        raise AssertionError("A constant training coordinate received a spurious positive scale.")
    for bad in (np.zeros(n), -np.ones(n)):
        try:
            fit_predict(x, y, xt, bad)
        except ValueError:
            pass
        else:
            raise AssertionError("Invalid training weights were accepted.")
    print("PASS: folds, full/endpoint OLS, rank-one SVD, exact hinge, integer weights, "
          "two-direction SSE, reader omissions, singular design, invalid weights")


if __name__ == "__main__":
    check()
