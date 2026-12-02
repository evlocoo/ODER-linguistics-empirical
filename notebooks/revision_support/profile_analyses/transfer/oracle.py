"""In-sample reference: fit a rank-one rule using the UCL target outcomes themselves."""

import os
from pathlib import Path
import json
import numpy as np
from transfer import load, fit


def oracle(target, ww, bmap):
    mu, sd, full, _ = bmap
    # Each individual evaluation direction gets its own oracle intercept and rank-1 slopes.
    w = ww / ww.sum()
    x = (target - mu) / sd
    y = x[:, ::-1]
    mx = np.einsum("psni,n->psi", x, w)
    my = mx[:, ::-1]
    xc = x - mx[:, :, None]
    yc = y - my[:, :, None]
    gr = xc.swapaxes(-2, -1) @ (w[:, None] * xc)
    cr = xc.swapaxes(-2, -1) @ (w[:, None] * yc)
    coef = np.linalg.solve(gr, cr)
    sf = coef.swapaxes(-2, -1) @ gr @ coef
    _, v = np.linalg.eigh(sf)
    u = v[:, :, :, -1:]
    rank = coef @ u @ u.swapaxes(-2, -1)

    def loss(e):
        return np.einsum("psni,psni,n->p", e, e, w)

    lo = loss(yc - xc @ rank)
    absolute = loss(y - x @ full)
    relative = loss(yc - xc @ full)
    return np.stack((1 - absolute / lo, 1 - relative / lo), axis=0)


s, t = load()
n = s.shape[2]
nt = t.shape[2]
rng = np.random.default_rng(20261122)
point = oracle(t, np.ones(nt), fit(s, np.ones(n)))
res = []
for k in range(1999):
    w = rng.multinomial(n, np.ones(n) / n)
    wt = rng.multinomial(nt, np.ones(nt) / nt)
    res.append(np.median(oracle(t, wt, fit(s, w)), axis=1))
out = dict(
    gain_vs_UCL_oracle_rank1=np.median(point, axis=1).tolist(),
    ci=np.quantile(res, [0.025, 0.975], axis=0).tolist(),
    positive=(point > 0).sum(axis=1).tolist(),
)
print(json.dumps(out))
(Path(os.environ["RESULT_DIR"]) / "oracle.json").write_text(json.dumps(out))
