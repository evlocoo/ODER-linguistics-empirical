"""Direct held-out prediction, using the released weighted model implementation."""

import os
import numpy as np
from check import fold_ids, fit_predict, pairs, fast
from pathlib import Path

base = Path(os.environ["RESULT_DIR"])
p = np.load(base / "profiles.npz")["p"]
n = p.shape[2]
# Resample whole readers. Check both observed and resampled fits against direct predictions.
weights = np.r_[
    np.ones((1, n)), np.random.default_rng(20261121).multinomial(n, [1 / n] * n, size=1)
]
for weight_id, weight in enumerate(weights):
    # Choose the first and last partitions at both point and weighted estimates.
    xv = p[[0, 15]]
    labs = fold_ids(n)
    errors = np.zeros((len(xv), 2, 2))
    for i, pp in enumerate(xv):
        for ass in labs:
            for f in range(5):
                tr, te = (ass != f), (ass == f)
                if not weight[te].any():
                    continue
                for k, l in pairs:
                    u, v = sorted(set(range(4)) - {k, l})
                    # Concatenating test source values avoids duplicate fits and
                    # scoring the nonlinear comparator: model-index mapping is
                    # exactly the published ordering, full=3 and reduced=0.
                    pred, ym, ys = fit_predict(
                        pp[k, tr],
                        pp[l, tr],
                        np.vstack([pp[u, te], pp[v, te], pp[k, te]]),
                        weight[tr],
                    )
                    for phat, t, sc, size in zip(
                        np.split(pred, 3), [v, u, l], [0, 0, 1], [0.5, 0.5, 1]
                    ):
                        y = (pp[t, te] - ym) / ys
                        diff = phat[:, [3, 0]] - y[:, None, :]
                        err = (diff**2).sum(axis=-1) * weight[te, None]
                        errors[i, sc] += size * err.sum(axis=0)
    gains = 1 - errors[:, :, 0] / errors[:, :, 1]
    got = fast(xv, nboot=1)[weight_id]
    np.testing.assert_allclose(got, gains, rtol=1e-8, atol=1e-9)
    print(weight_id, np.max(abs(got - gains)), flush=True)
