"""Native-grid vertical-blink transfer sensitivity, calibrated outside target epochs.

All signals are microvolts. No channel is filtered, rereferenced, or overwritten.
The two ocular labels must be confirmed from acquisition documentation before use.
"""
import numpy as np
from scipy.signal import find_peaks

DEFAULT_ROI = ("FCz", "Cz", "CPz", "Pz")


def _indices(channel_names, labels):
    names = [str(name).strip().casefold() for name in channel_names]
    indices = []
    for label in labels:
        key = str(label).strip().casefold()
        if names.count(key) != 1:
            raise ValueError(f"Expected one unambiguous channel for {label!r}")
        indices.append(names.index(key))
    if len(set(indices)) != len(indices):
        raise ValueError("Eye and ROI labels must identify different recorded channels")
    return indices


def _sample_indices(values, n, name, *, allow_end=False):
    values = np.asarray(values)
    if values.size == 0:
        return np.empty(0, dtype=int)
    if values.ndim != 1 or not np.issubdtype(values.dtype, np.integer):
        raise ValueError(f"{name} must contain zero-based integer sample indices")
    if np.any(values < 0) or np.any(values >= n + int(allow_end)):
        raise ValueError(f"{name} contains an out-of-range sample")
    return np.unique(values)


def _bipolar(data, idx, start, stop):
    # Cast before subtraction; support integer and disk-backed float32 input.
    return np.subtract(data[idx[0], start:stop], data[idx[1], start:stop], dtype=np.float64)


def _mask_overlap(score, intervals, width):
    # Step support at center k is [k-width, k+width).
    for left, right in intervals:
        if left < right:
            score[max(0, left-width+1):min(len(score), right+width)] = -np.inf


def _eye_steps(eye, width):
    n = eye.size
    result = np.full(n, np.nan)
    if n < 2*width:
        return result
    finite = np.isfinite(eye)
    prefix = np.empty(n+1)
    prefix[0] = 0
    np.cumsum(np.where(finite, eye, 0.0), out=prefix[1:])
    diff = (prefix[2*width:] - 2*prefix[width:-width] + prefix[:-2*width]) / width
    if not finite.all():
        bad = np.r_[0, np.cumsum(~finite)]
        diff[bad[2*width:] != bad[:-2*width]] = np.nan
    result[width:n-width+1] = diff
    return result


def fit_blink_transfer(eeg_uv, channel_names, fs, target_samples, *, fp2, lower_eye,
                       roi=DEFAULT_ROI, breaks=(), invalid_intervals=()):
    """Return calibrated slopes and honest held-out transfer diagnostics.

    eeg_uv is indexed [channel, sample]. target_samples are target onset indices.
    breaks are first samples of new continuous segments. invalid_intervals optionally
    specifies known unusable or saturated half-open sample ranges. Calibration excludes
    any 200-ms step window overlapping a target's [-200,+800] ms epoch, a marked bad
    interval, a break, or nonfinite data. Fewer than 10 valid detections yields beta=None.
    Scratch arrays for detection are one continuous bipolar channel and running sums.
    """
    if len(eeg_uv.shape) != 2 or len(channel_names) != eeg_uv.shape[0]:
        raise ValueError("Expected (channels,samples) microvolt data matching channel_names")
    if not np.isfinite(fs) or fs < 20:
        raise ValueError("Invalid sampling rate")
    n = eeg_uv.shape[1]
    targets = _sample_indices(target_samples, n, "targets")
    if not len(targets):
        raise ValueError("Critical target sample indices are required for calibration masking")
    cut = _sample_indices(breaks, n, "breaks", allow_end=True)
    width = round(.100*fs)
    spacing = int(np.ceil(.400*fs))
    idx = _indices(channel_names, [fp2, lower_eye, *roi])
    eye = _bipolar(eeg_uv, idx, 0, n)
    steps = _eye_steps(eye, width)
    score = np.where(np.isfinite(steps), np.abs(steps), -np.inf)
    before, after = round(.200*fs), round(.800*fs)
    _mask_overlap(score, ((t-before, t+after+1) for t in targets), width)
    for left, right in invalid_intervals:
        if int(left) != left or int(right) != right or not 0 <= left <= right <= n:
            raise ValueError("Invalid half-open sample interval")
        _mask_overlap(score, [(int(left), int(right))], width)
    edges = np.unique(np.r_[0, cut, n])
    detections = []
    for start, stop in zip(edges[:-1], edges[1:]):
        # A center k requires k-width >= start and k+width <= stop.
        valid = score[start+width:stop-width+1] if stop-start >= 2*width else []
        if len(valid):
            # Padding allows an admissible center at either boundary to win.
            padded = np.r_[-np.inf, valid, -np.inf]
            offsets = find_peaks(padded, height=100.0, distance=spacing)[0] - 1
            detections.extend(start+width+offsets)
    centers, rows = [], []
    for k in detections:
        scalp = np.asarray(eeg_uv[idx[2:], k-width:k+width], dtype=float)
        if np.isfinite(scalp).all():
            step = scalp[:, width:].mean(axis=1) - scalp[:, :width].mean(axis=1)
            centers.append(int(k))
            rows.append(step / steps[k])
    output = dict(status="insufficient_calibration", roi=list(roi), beta=None,
                  n_events=len(rows), event_samples=centers, held_out=None)
    if len(rows) < 10:
        return output
    ratios = np.asarray(rows)
    odd = np.arange(len(rows)) % 2 == 0
    # Each event is scored using the coefficients estimated on the other fold.
    fold_odd = np.median(ratios[odd], axis=0)
    fold_even = np.median(ratios[~odd], axis=0)
    crossfit = np.where(odd[:, None], fold_even, fold_odd)
    raw = np.median(np.abs(ratios), axis=0)
    residual = np.median(np.abs(ratios-crossfit), axis=0)
    output.update(status="ok", beta=np.median(ratios, axis=0).tolist(),
                  held_out=dict(raw_median_abs_ratio=raw.tolist(),
                                corrected_median_abs_ratio=residual.tolist(),
                                beta_from_odd=fold_odd.tolist(), beta_from_even=fold_even.tolist(),
                                lower_after_correction=(residual<raw).tolist()))
    return output


def correct_roi_segment(eeg_uv, channel_names, start, stop, *, fp2, lower_eye,
                        roi=DEFAULT_ROI, beta):
    """Return corrected ROI signal (microvolts), for slice [start,stop)."""
    if beta is None:
        raise ValueError("No calibrated correction coefficients supplied")
    idx = _indices(channel_names, [fp2, lower_eye, *roi])
    beta = np.asarray(beta, dtype=float)
    if beta.shape != (len(roi),) or not np.isfinite(beta).all():
        raise ValueError("Expected one finite coefficient per ROI channel")
    if not 0 <= start < stop <= eeg_uv.shape[1]:
        raise ValueError("Invalid ROI slice")
    eye = _bipolar(eeg_uv, idx, start, stop)
    return np.asarray(eeg_uv[idx[2:], start:stop], dtype=float) - beta[:, None]*eye
