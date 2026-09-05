from pathlib import Path

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
INPUT = ROOT / "outputs" / "phase3" / "erp_phase3_resolution_subject_metrics.csv"
OUTPUT = ROOT / "outputs" / "phase3" / "erp_phase3_tie_sensitivity.csv"

BOOTSTRAPS = 2000
BOOTSTRAP_SEED = 2026071222
PERMUTATIONS = 5000
PERMUTATION_SEED = 2026071223


def corr(x, y):
    x = np.asarray(x, float)
    y = np.asarray(y, float)
    ok = np.isfinite(x) & np.isfinite(y)
    x = x[ok] - np.mean(x[ok])
    y = y[ok] - np.mean(y[ok])
    denominator = np.sqrt(np.sum(x * x) * np.sum(y * y))
    return float(np.sum(x * y) / denominator)


def fisher_average(r1, r2):
    values = np.clip([r1, r2], -0.999999, 0.999999)
    return float(np.tanh(np.mean(np.arctanh(values))))


def contrast(frame, subjects, sample=None, permutation=None):
    def arrays(resolution):
        subset = frame[frame["resolution"].eq(resolution)]
        a = subset[subset["half"].eq("A")].set_index("subject").loc[subjects]
        b = subset[subset["half"].eq("B")].set_index("subject").loc[subjects]
        ta = a["peak_latency"].to_numpy(float)
        tb = b["peak_latency"].to_numpy(float)
        la = a["late_minus_early_mean"].to_numpy(float)
        lb = b["late_minus_early_mean"].to_numpy(float)
        if sample is not None:
            ta, tb, la, lb = ta[sample], tb[sample], la[sample], lb[sample]
        if permutation is not None:
            la, lb = la[permutation], lb[permutation]
        r_ab = corr(ta, lb)
        r_ba = corr(tb, la)
        return fisher_average(r_ab, r_ba)

    native = arrays("native")
    k3 = arrays("3")
    delta = float(np.arctanh(np.clip(native, -.999999, .999999))
                  - np.arctanh(np.clip(k3, -.999999, .999999)))
    return native, k3, delta


def analyze(frame, subjects, sensitivity):
    native, k3, observed = contrast(frame, subjects)

    bootstrap_rng = np.random.default_rng(BOOTSTRAP_SEED)
    boot = []
    for _ in range(BOOTSTRAPS):
        sample = bootstrap_rng.integers(0, len(subjects), len(subjects))
        boot.append(contrast(frame, subjects, sample=sample)[2])

    permutation_rng = np.random.default_rng(PERMUTATION_SEED)
    null = []
    for _ in range(PERMUTATIONS):
        permutation = permutation_rng.permutation(len(subjects))
        null.append(contrast(frame, subjects, permutation=permutation)[2])

    return {
        "sensitivity": sensitivity,
        "n_subjects": len(subjects),
        "native_symmetric_r": native,
        "k3_symmetric_r": k3,
        "native_minus_k3_fisher_z": observed,
        "bootstrap_ci_low": float(np.quantile(boot, .025)),
        "bootstrap_ci_high": float(np.quantile(boot, .975)),
        "shared_permutation_p_one_sided": (int(np.sum(np.asarray(null) >= observed)) + 1)
        / (PERMUTATIONS + 1),
        "bootstrap_iterations": BOOTSTRAPS,
        "bootstrap_seed": BOOTSTRAP_SEED,
        "permutation_iterations": PERMUTATIONS,
        "permutation_seed": PERMUTATION_SEED,
        "role": "post_diagnostic_sensitivity_primary_unchanged",
    }


def main():
    frame = pd.read_csv(INPUT, dtype={"resolution": str})
    all_subjects = sorted(frame["subject"].unique())

    excluded = [subject for subject in all_subjects if subject != "sub-040"]
    exclusion_result = analyze(frame, excluded, "exclude_flat_sub_040")

    harmonized = frame.copy()
    mask = harmonized["resolution"].eq("native") & harmonized["subject"].eq("sub-040")
    harmonized.loc[mask, "peak_latency"] = 400.0
    harmonized_result = analyze(harmonized, all_subjects, "harmonize_native_flat_tie_to_mean_400ms")

    output = pd.DataFrame([exclusion_result, harmonized_result])
    output.to_csv(OUTPUT, index=False)
    print(output.to_string(index=False))


if __name__ == "__main__":
    main()
