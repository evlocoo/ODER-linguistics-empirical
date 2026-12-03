"""Evaluate a fixed Natural Stories rule on exact-offset and adjusted UCL profiles."""

import os
import numpy as np
import json
from pathlib import Path
from transfer import load, fit, evaluate

s, t = load("exact")
_, a = load("adjusted")
n = s.shape[2]
nt = t.shape[2]
full = fit(s, np.ones(n))


def score(w, model):
    return np.stack([np.median(evaluate(x, w, model), axis=-1) for x in [t, a]])


point = score(np.ones(nt), full)
rng = np.random.default_rng(20261122)
res = []
for k in range(1999):
    w = rng.multinomial(n, np.ones(n) / n)
    wt = rng.multinomial(nt, np.ones(nt) / nt)
    res.append(score(wt, fit(s, w)))
out = dict(
    order=["exact", "adjusted"],
    point=point.tolist(),
    ci=np.quantile(res, [0.025, 0.975], axis=0).tolist(),
)
(Path(os.environ["RESULT_DIR"]) / "surfaces.json").write_text(json.dumps(out))
print(json.dumps(out))
