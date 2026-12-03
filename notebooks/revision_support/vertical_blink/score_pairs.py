"""Score paired N400 timing and localization summaries for a fixed participant cohort."""
import argparse
import json
from pathlib import Path
import numpy as np
import pandas as pd

KEY = ["subject", "resolution", "half"]
VALUES = ["peak_latency", "late_minus_early_mean"]
RESOLUTIONS = ("native", "3")
DIRECTIONS = ("A_timing_B_localization_r", "B_timing_A_localization_r")


def read_scores(path, evaluable=None):
    data = pd.read_csv(path, dtype={key: str for key in KEY})
    for col in KEY + VALUES:
        if col not in data:
            raise ValueError(f"{path} lacks {col}")
    if evaluable is not None:
        missing = set(evaluable).difference(data.subject)
        if missing:
            raise ValueError(f"{path} lacks requested subject IDs: {sorted(missing)}")
        data = data.loc[data.subject.isin(evaluable)]
    if "split_role" in data:
        data = data.loc[data.split_role.eq("primary_locked")]
    if "seed" in data and not data.seed.eq(2026071221).all():
        raise ValueError("Scores must use the locked trial assignment")
    data = data.loc[data.resolution.isin(RESOLUTIONS), KEY + VALUES]
    if data.empty or data[KEY].isna().any().any() or data.duplicated(KEY).any():
        raise ValueError(f"Missing or duplicate score keys in {path}")
    subjects = sorted(data.subject.unique())
    index = pd.MultiIndex.from_product([subjects, RESOLUTIONS, ("A", "B")], names=KEY)
    scores = data.set_index(KEY)
    if len(index.difference(scores.index)) or len(scores.index.difference(index)):
        raise ValueError(f"Incomplete subject × resolution × half design in {path}")
    array = scores.loc[index, VALUES].to_numpy(dtype=float)
    if not np.isfinite(array).all():
        raise ValueError(f"Nonfinite score in {path}")
    return subjects, array.reshape(len(subjects), 2, 2, 2)


def draws_from_file(path, subjects):
    data = pd.read_csv(path, dtype={"subject": str})
    if data.duplicated(["iteration", "draw_position"]).any():
        raise ValueError("Duplicate bootstrap iteration/position")
    draws = data.pivot(index="iteration", columns="draw_position", values="subject")
    if not draws.index.equals(pd.Index(range(2000))) or not draws.columns.equals(pd.Index(range(len(subjects)))):
        raise ValueError("Expected 2,000 consecutively labeled draws of cohort size")
    if set(draws.stack().unique()) != set(subjects) or draws.isna().any().any():
        raise ValueError("Bootstrap IDs do not match the supplied cohort")
    return pd.Index(subjects).get_indexer(draws.to_numpy().flatten()).reshape(draws.shape)


def correlations(x, y):
    x = x - x.mean(axis=1, keepdims=True)
    y = y - y.mean(axis=1, keepdims=True)
    denom = np.sqrt((x*x).sum(axis=1) * (y*y).sum(axis=1))
    cross = (x*y).sum(axis=1)
    return np.divide(cross, denom, out=np.full_like(cross, np.nan), where=denom > 0)


def score(array, rows):
    # Axes: draws, subject positions, resolution, trial half, operator
    sampled = array[rows]
    ab = correlations(sampled[:,:,:,0,0], sampled[:,:,:,1,1])
    ba = correlations(sampled[:,:,:,1,0], sampled[:,:,:,0,1])
    def fisher(r):
        valid = np.abs(r) < 1
        return np.arctanh(r, out=np.full_like(r, np.nan), where=valid)
    sym_z = (fisher(ab) + fisher(ba)) / 2
    return dict(zip((*DIRECTIONS, "symmetric_z", "symmetric_r"), (ab, ba, sym_z, np.tanh(sym_z))))


def estimates(point, boots):
    invalid = int((~np.isfinite(boots)).sum())
    ci = np.quantile(boots, [.025,.975]).tolist() if not invalid and np.isfinite(point) else None
    return {"estimate": float(point) if np.isfinite(point) else None,
            "ci95": ci, "undefined_bootstrap_draws": invalid}


def section(point, boots):
    result = {
        resolution: {name: estimates(values[0,j], boots[name][:,j])
                     for name, values in point.items()}
        for j, resolution in enumerate(RESOLUTIONS)
    }
    key = "symmetric_z"
    result["native_minus_3_z"] = estimates(point[key][0,0] - point[key][0,1],
                                            boots[key][:,0] - boots[key][:,1])
    return result


def run(uncorrected, corrected, draws, cohort=None):
    evaluable = None
    if cohort is not None:
        data = pd.read_csv(cohort, dtype={"subject": str})
        if data.columns.tolist() != ["subject"] or data.subject.isna().any() or data.subject.duplicated().any():
            raise ValueError("The evaluable-subjects CSV must have one subject column and unique complete IDs")
        evaluable = sorted(data.subject)
        if not evaluable:
            raise ValueError("Empty evaluable cohort")
    subjects, uncorrected_scores = read_scores(uncorrected, evaluable)
    # Each comparison uses the same archived participant draw in both directions/surfaces.
    if cohort is None or len(subjects) == 40:
        boot_ids = draws_from_file(draws, subjects)
        draw_source = "archived subject IDs"
    else:
        if not set(evaluable).issubset({f"sub-{i:03d}" for i in range(1, 41)}):
            raise ValueError("Unexpected participant ID in declared subset")
        boot_ids = np.random.default_rng(2026071222).integers(len(subjects), size=(2000,len(subjects)))
        draw_source = "explicit evaluable subset, sorted subject IDs, PCG64 seed 2026071222"
    ids = np.arange(len(subjects))[None,:]
    point = score(uncorrected_scores, ids)
    boots = score(uncorrected_scores, boot_ids)
    out = {"subjects": subjects, "n_participants": len(subjects), "draw_source": draw_source, "n_draws": len(boot_ids), "uncorrected": section(point,boots)}
    if corrected is not None:
        other_subjects, corrected_scores = read_scores(corrected, evaluable)
        if other_subjects != subjects:
            raise ValueError("Uncorrected and corrected cohorts differ; do not silently remove subjects")
        new_point = score(corrected_scores, ids)
        new_boots = score(corrected_scores, boot_ids)
        out["corrected"] = section(new_point,new_boots)
        out["corrected_minus_uncorrected"] = section(
            {k: new_point[k] - point[k] for k in point},
            {k: new_boots[k] - boots[k] for k in boots})
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--uncorrected", type=Path, required=True)
    parser.add_argument("--corrected", type=Path)
    parser.add_argument("--draws", type=Path, default=Path(__file__).parent / "bootstrap_draws.csv")
    parser.add_argument("--evaluable-subjects", type=Path, help="Prespecified evaluable subset, one subject per row with subject header")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = json.dumps(run(args.uncorrected,args.corrected,args.draws,args.evaluable_subjects), indent=2, allow_nan=False) + "\n"
    if args.output is None:
        print(result,end="")
    else:
        args.output.write_text(result)

if __name__ == "__main__":
    main()
