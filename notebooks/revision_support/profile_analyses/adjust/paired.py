"""Paired reader-bootstrap gain intervals for the exact and decomposed profiles."""

import os
import json
import sys
from pathlib import Path
import numpy as np

sys.path.insert(0, os.environ["UCL_WORK"])
from rank_ci import rank_gain_ci

root = Path(os.environ["RESULT_DIR"])
p = np.load(root / "components.npz")
fits = {}
result = {}
for key in ["exact", "aligned", "orthogonal", "partial", "pair_marginal"]:
    f = rank_gain_ci(p[key])["rank_one"]
    assert f["invalid_draw_count"] == 0
    fits[key] = f
    result[key] = [f["point"], *f["ci95"]]
for a, b in [
    ("exact", "partial"),
    ("aligned", "orthogonal"),
    ("partial", "orthogonal"),
    ("pair_marginal", "exact"),
]:
    result[f"{a} minus {b}"] = [
        fits[a]["point"] - fits[b]["point"],
        *np.quantile(fits[a]["draws"] - fits[b]["draws"], [0.025, 0.975]),
    ]
(root / "paired.json").write_text(json.dumps(result, indent=2))
print(result)
