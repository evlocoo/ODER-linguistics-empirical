"""Rebuild the locked N400 scores and the native-grid vertical-blink sensitivity."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.io import loadmat

from blink import DEFAULT_ROI, fit_blink_transfer
from score_pairs import run as compare_scores

ROOT = Path(__file__).resolve().parent
REFERENCE = ROOT / "reference"
MEASURES = ["peak_latency", "late_minus_early_mean"]


def checked_file(path, entry):
    if path.stat().st_size != entry.file_size_bytes:
        raise ValueError(f"Size mismatch for {path}")
    with path.open("rb") as fh:
        digest = hashlib.file_digest(fh, "sha256").hexdigest()
    if digest != entry.sha256:
        raise ValueError(f"SHA-256 mismatch for {path}")


def score_wave(wave, t):
    """Native sample scores and exact overlap-weighted three-bin means."""
    def mean_at(left, right):
        return wave[(t >= left) & (t <= right)].mean()

    window = (t >= .300) & (t <= .500)
    peak = t[window][np.argmax(wave[window])] * 1000
    native = (peak, mean_at(.380, .500) - mean_at(.300, .380))
    edges = np.linspace(.300, .500, 4)
    values = []
    for i in range(3):
        lo = t >= edges[i] - 1e-12
        hi = t <= edges[i+1] + 1e-12 if i == 2 else t < edges[i+1] - 1e-12
        values.append(wave[lo & hi].mean())
    values = np.array(values)
    centers = (edges[1:] + edges[:-1]) / 2
    def interval_mean(left, right):
        widths = np.maximum(0, np.minimum(edges[1:], right) - np.maximum(edges[:-1], left))
        return np.dot(widths, values) / (right-left)
    coarse_peak = centers[values == values.max()].mean() * 1000
    coarse = (coarse_peak, interval_mean(.380, .500) - interval_mean(.300, .380))
    return {"native": native, "3": coarse}


def participant(raw_dir, subject, manifest, assignment, archived):
    files = manifest.query("subject == @subject")
    signal = files.loc[files.file_role=="continuous EEG samples"].iloc[0]
    checked_file(raw_dir / signal.relative_path, signal)
    original_header = files.loc[files.file_role=="EEGLAB header"].iloc[0]
    header = raw_dir / original_header.relative_path
    # The NEMAR mirror rewrote the MAT container, while preserving the voltage
    # stream and event table byte-for-byte. Validate contents before using it.
    mirror = header.with_name(header.stem+"_nemar.set")
    if mirror.exists():
        header = mirror
        mirror_manifest = pd.read_csv(REFERENCE/"nemar_acquisition_integrity.csv").set_index("subject")
        with header.open("rb") as fh:
            if hashlib.file_digest(fh,"sha256").hexdigest() != mirror_manifest.loc[subject,"NEMAR_set_SHA256"]:
                raise ValueError(f"{subject}: mirror header hash mismatch")
        event_entry = files.loc[files.file_role=="event table"].iloc[0]
        event_path = raw_dir / event_entry.relative_path
        mirror_events = event_path.with_name(event_path.stem+"_nemar.tsv")
        checked_file(mirror_events, event_entry)
    else:
        checked_file(header, original_header)
    eeg = loadmat(header, simplify_cells=True)["EEG"]
    fs = int(eeg["srate"])
    names = [c["labels"] for c in eeg["chanlocs"]]
    if mirror.exists():
        channel_path = header.with_name(f"{subject}_task-N400_channels.tsv")
        channel_table = pd.read_csv(channel_path,sep="\t")
        if channel_table.name.tolist() != names or set(channel_table.units) != {"microV"}:
            raise ValueError(f"{subject}: mirror channel map or units mismatch")
        evt = pd.read_csv(mirror_events,sep="\t",dtype={"value":str})
        header_events = [(str(e["type"]), float(e["latency"])) for e in eeg["event"]]
        if list(zip(evt.value,evt["sample"])) != header_events:
            raise ValueError(f"{subject}: mirror markers disagree with original event table")
    if int(eeg["nbchan"])*int(eeg["pnts"])*4 != signal.file_size_bytes:
        raise ValueError(f"{subject}: header dimensions disagree with frozen voltage file")
    if fs != 1024 or not {"VEOG_lower", "FP2", *DEFAULT_ROI}.issubset(names):
        raise ValueError(f"{subject}: unexpected sensor layout or sample rate")
    data_file = header.parent / eeg["data"]
    if data_file != raw_dir / files.loc[files.file_role == "continuous EEG samples","relative_path"].item():
        raise ValueError(f"{subject}: unexpected recording filename in header")
    samples = np.memmap(data_file, mode="r", dtype="<f4", order="F",
                        shape=(int(eeg["nbchan"]), int(eeg["pnts"])))
    events = eeg["event"]
    targets = []
    selected_indices = []
    trial_rows = assignment[assignment.subject == subject].sort_values(["half", "condition", "half_order"])
    for row in trial_rows.itertuples():
        event = events[row.event_index_zero_based]
        code = str(event["type"]).strip()
        if code != str(row.event_code) or float(event["latency"]) != row.latency_sample_1based:
            raise ValueError(f"{subject}: event identity mismatch at {row.event_index_zero_based}")
        if not code.startswith({"expected":"21", "unexpected":"22"}[row.condition]):
            raise ValueError(f"{subject}: event condition mismatch")
        selected_indices.append(row.event_index_zero_based)
        targets.append(round(float(event["latency"])) - 1)
    eligible = {i for i, e in enumerate(events) if str(e["type"]).strip().startswith(("21","22"))}
    if set(selected_indices) != eligible or len(eligible) != 120:
        raise ValueError(f"{subject}: expected exactly the same 120 targets")
    if not (trial_rows.groupby(["condition","half"]).size().to_numpy() == 30).all():
        raise ValueError(f"{subject}: trial balance mismatch")
    for (_, _), group in trial_rows.groupby(["condition", "half"]):
        ordered = group.sort_values("half_order").event_index_zero_based.to_numpy(dtype="int64")
        if hashlib.sha256(ordered.tobytes()).hexdigest() != group.half_event_index_sha256.iloc[0]:
            raise ValueError(f"{subject}: split registry digest mismatch")
    breaks = [int(np.ceil(float(e["latency"]))) - 1 for e in events if "boundary" in str(e["type"]).lower()]
    qc = fit_blink_transfer(samples, names, fs, np.array(targets), fp2="FP2",
                            lower_eye="VEOG_lower", breaks=breaks)
    offsets = np.arange(round(-.2*fs), round(.8*fs)+1)
    t = offsets / fs
    base = (t >= -.2-1e-12) & (t <= 1e-12)
    roi = [names.index(name) for name in DEFAULT_ROI]
    eye = [names.index(name) for name in ("FP2","VEOG_lower")]
    roi_epochs, eye_epochs = [], []
    for onset in targets:
        if onset + offsets[0] < 0 or onset + offsets[-1] >= samples.shape[1]:
            raise ValueError(f"{subject}: invalid epoch")
        seg = slice(onset + offsets[0], onset + offsets[-1]+1)
        scalp = np.asarray(samples[roi,seg], dtype=float).mean(axis=0)
        veog = np.subtract(samples[eye[0],seg], samples[eye[1],seg], dtype=float)
        roi_epochs.append(scalp - scalp[base].mean())
        eye_epochs.append(veog - veog[base].mean())
    roi_epochs, eye_epochs = np.array(roi_epochs), np.array(eye_epochs)
    if not np.isfinite(roi_epochs).all() or not np.isfinite(eye_epochs).all():
        raise ValueError(f"{subject}: nonfinite target measurements")
    surfaces = {"uncorrected": roi_epochs}
    if qc["status"] == "ok":
        # Linear correction and baseline commute with the channel and trial averages.
        surfaces["corrected"] = roi_epochs - np.mean(qc["beta"])*eye_epochs
    half = trial_rows.half.to_numpy()
    condition = trial_rows.condition.to_numpy()
    targetwin = (t >= .300) & (t <= .500)
    eog_diff = (eye_epochs[condition=="unexpected"].mean(0)-eye_epochs[condition=="expected"].mean(0))
    qc["target_veog_unrelated_minus_related_uv"] = float(eog_diff[targetwin].mean())
    qc["n_boundaries"] = len(breaks)
    qc["targets_checked"] = len(targets)
    qc["voltage_hash_verified"] = True
    qc["header_source"] = "verified NEMAR mirror" if mirror.exists() else "frozen release"
    rows = []
    for version, epochs in surfaces.items():
        for h in ["A","B"]:
            related = epochs[(half==h) & (condition=="expected")].mean(axis=0)
            unrelated = epochs[(half==h) & (condition=="unexpected")].mean(axis=0)
            scores = score_wave(np.maximum(related-unrelated,0), t)
            for resolution,(latency, loc) in scores.items():
                if version == "uncorrected":
                    expected = archived.loc[(subject,resolution,h),MEASURES].to_numpy(dtype=float)
                    np.testing.assert_allclose([latency,loc],expected,atol=1e-9,rtol=1e-10,
                                               err_msg=f"{subject}/{resolution}/{h}: archived scores differ")
                rows.append(dict(subject=subject,version=version,half=h,resolution=resolution,
                                 peak_latency=latency, late_minus_early_mean=loc))
    return rows, qc


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("raw", type=Path, help="Root with sub-XXX/eeg native .set and .fdt files")
    parser.add_argument("--output", type=Path, default=ROOT/"results")
    args = parser.parse_args()
    manifest = pd.read_csv(REFERENCE/"phase3_erp_input_manifest_frozen.csv")
    assignment = pd.read_csv(REFERENCE/"erp_primary_locked_trial_indices.csv")
    archived = pd.read_csv(REFERENCE/"archive_scores.csv",dtype={"resolution":str})
    archived = archived.query("split_role=='primary_locked'").set_index(["subject","resolution","half"])
    all_rows, diagnostics = [], {}
    for subject in sorted(assignment.subject.unique()):
        rows, qc = participant(args.raw, subject, manifest, assignment, archived)
        all_rows.extend(rows)
        diagnostics[subject] = qc
    args.output.mkdir(parents=True,exist_ok=True)
    results = pd.DataFrame(all_rows)
    for version,group in results.groupby("version"):
        group.drop(columns="version").to_csv(args.output/f"{version}.csv",index=False)
    qc_file = args.output/"blink_diagnostics.json"
    qc_file.write_text(json.dumps(diagnostics, indent=2, allow_nan=False)+"\n")
    evaluable = [s for s,q in diagnostics.items() if q["status"]=="ok"]
    subset_path = None
    if len(evaluable) != len(diagnostics):
        subset_path = args.output/"evaluable.csv"
        pd.DataFrame({"subject":evaluable}).to_csv(subset_path,index=False)
    comparison = compare_scores(args.output/"uncorrected.csv",args.output/"corrected.csv",
                                REFERENCE/"bootstrap_draws.csv",subset_path)
    (args.output/"paired_results.json").write_text(json.dumps(comparison,indent=2,allow_nan=False)+"\n")


if __name__ == "__main__":
    main()
