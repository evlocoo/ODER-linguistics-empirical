"""Test recovery of a known person-by-load shape on the observed word-level design."""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd


SEEDS = (260111, 260112, 260113)
EFFECT_SDS = (0.0, 0.008, 0.020, 0.050)
CONTRASTS = np.array([[-1, 0, 1], [1, -2, 1]]) / np.sqrt([[2], [6]])


def synthetic_response_parts(words, layout, seed):
    """Return a nuisance-only response and one unit of stable sensitivity.

    Adjacent trials share sentence, word and participant effects. Each measured
    response is reused for every lag in which that displayed word is the target.
    """
    rng = np.random.default_rng(seed)
    n_readers, n_words = len(layout["readers"]), len(words)
    # Consecutive zero-based sentence IDs support the reader-by-sentence array.
    sentence = np.unique(words["sentence"].to_numpy(), return_inverse=True)[1]
    n_sentences = sentence.max() + 1
    s = words["s"].fillna(0).to_numpy()
    load = words["load"].to_numpy()
    interaction = s * load
    nuisance = (
        6.0 + rng.normal(0, 0.07, n_words)
        + rng.normal(0, 0.04, n_sentences)[sentence]
        + rng.normal(0, 0.15, n_readers)[:, None]
        + rng.normal(0, 0.06, (n_readers, n_sentences))[:, sentence]
        + rng.normal(0, 0.30, (n_readers, n_words))
    )
    surprisal_effect = rng.normal(0, 0.015, (n_readers, 3))
    load_effect = rng.normal(0, 0.01, (n_readers, 3))
    common_shape = np.array([0.012, 0.007, -0.005])
    person_level = rng.normal(0, 0.006, n_readers)[:, None]
    interaction_effect = person_level + common_shape
    shape = rng.normal(size=(n_readers, 2)) @ CONTRASTS
    injected = np.zeros_like(nuisance)
    for lag in range(3):
        focal = np.flatnonzero(sentence[:n_words-lag] == sentence[lag:])
        target = focal + lag
        nuisance[:, target] += (
            surprisal_effect[:, lag, None] * s[focal]
            + load_effect[:, lag, None] * load[focal]
            + interaction_effect[:, lag, None] * interaction[focal]
        )
        injected[:, target] += shape[:, lag, None] * interaction[focal]
    index = layout["reader"], layout["word_index"]
    return nuisance[index], injected[index]


def calibrate(design_dir, scorer_dir):
    sys.path.insert(0, str(scorer_dir))
    from score import LoadDesign, point

    words = pd.read_csv(design_dir/"stimuli.tsv", sep="\t")
    design = LoadDesign(design_dir)
    results = []
    with np.load(design_dir/"layout.npz", allow_pickle=False) as source:
        layout = {key: source[key] for key in ("reader", "word_index", "readers")}
    for seed in SEEDS:
        nuisance, injection = synthetic_response_parts(words, layout, seed)
        # Each regression estimate and the mean-speed input are linear in y.
        # Reuse those sufficient results across the four prespecified scales.
        baseline_profile = design.profiles(nuisance)
        injection_profile = design.profiles(injection)
        for scale in EFFECT_SDS:
            profile = baseline_profile + scale * injection_profile
            if seed == SEEDS[0] and scale == EFFECT_SDS[-1]:
                check = design.profiles(nuisance + scale * injection)
                np.testing.assert_allclose(profile, check, atol=1e-10, rtol=1e-10)
            results.append({"seed":seed, "injected_log_time_contrast_sd":scale, "held_out_gain":point(profile)})
    return {"retained_readers":int(design.valid.sum()), "partitions":len(design.assign), "results":results}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--design", type=Path, required=True, help="Prepared word and design tables")
    parser.add_argument("--scorer", type=Path, default=Path(__file__).resolve().parent, help="Directory containing score.py")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = calibrate(args.design, args.scorer.resolve())
    args.output.write_text(json.dumps(result, indent=2)+"\n")
    for line in result["results"]:
        print(line)
