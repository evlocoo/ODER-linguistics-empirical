"""Reader lag profiles for sentence-disjoint self-paced reading transfers."""

import numpy as np
import pandas as pd


CONTRASTS = np.array([[-1.0, 0.0, 1.0], [1.0, -2.0, 1.0]]) / np.sqrt([[2.0], [6.0]])
TOKEN_KEY = ["sent_nr", "word_pos"]


def _stimulus_features(stimuli):
    # Count each displayed position once, irrespective of readers, skips, or latency.
    tokens = stimuli[TOKEN_KEY + ["word"]].drop_duplicates().copy()
    if tokens.isna().any().any() or tokens.duplicated(TOKEN_KEY).any():
        raise ValueError("Each stimulus position must have exactly one observed word.")
    normalized = tokens["word"].astype(str).str.casefold()
    tokens["length"] = tokens["word"].astype(str).str.len()
    tokens["frequency"] = np.log(normalized.map(normalized.value_counts()).astype(float))
    by_sentence = tokens.groupby("sent_nr", sort=False)["word_pos"]
    first = by_sentence.transform("min")
    last = by_sentence.transform("max")
    tokens["relative"] = (tokens["word_pos"] - first) / (last - first).clip(lower=1)
    tokens["final"] = (tokens["word_pos"] == last).astype(float)
    return tokens.drop(columns="word")


def _aligned_indices(groups, positions, lag, exact):
    indices = np.arange(len(groups))
    if lag == 0 or not len(groups):
        return indices, indices
    if not exact:
        before, after = indices[:-lag], indices[lag:]
    else:
        stride = int(positions.max() - positions.min()) + 1 + lag
        codes = groups * stride + positions - positions.min()
        target = codes + lag
        after = np.searchsorted(codes, target)
        inside = after < len(codes)
        before, after = indices[inside], after[inside]
        present = codes[after] == target[inside]
        before, after = before[present], after[present]
    same_group = groups[before] == groups[after]
    return before[same_group], after[same_group]


def build_profiles(frame, assignments, sentence_ids, reader_ids, *,
                   mode="retained", transform="log", stimuli=None, min_pairs=5, return_slopes=False):
    """Return contrasts (partitions, A/B, readers, 2) and pair counts (..., 3).

    assignments[p,s] is 0 for side A, 1 for side B. Input reader and sentence
    order is preserved. The two output axes are endpoint trend and curvature.
    'retained' advances along surviving rows; 'exact' requires word_pos+k.
    'adjusted' requires exact offsets and log RT, with a separate partial
    slope at each lag. Values are NaN for unsupported/undefined profiles.
    Optional stimuli is the complete stimulus inventory (sent_nr, word_pos,
    word). By default, the inventory comes from frame before any filtering.
    """
    if mode not in {"retained", "exact", "adjusted"} or transform not in {"log", "raw"}:
        raise ValueError("Unknown mode or transform.")
    adjusted = mode == "adjusted"
    if adjusted and transform != "log":
        raise ValueError("The adjusted diagnostic is defined for log RT.")
    if min_pairs < 1:
        raise ValueError("min_pairs must be positive.")
    readers, sentences = pd.Index(reader_ids), pd.Index(sentence_ids)
    if (not len(readers) or not len(sentences) or
            not readers.is_unique or not sentences.is_unique):
        raise ValueError("reader_ids and sentence_ids must be nonempty and unique.")
    membership = np.asarray(assignments)
    if (membership.ndim != 2 or membership.shape[1] != len(sentences) or
            membership.shape[0] < 1 or not np.isin(membership, [0, 1]).all()):
        raise ValueError("Expected binary partition-by-sentence assignments.")
    n_readers, n_sentences = len(readers), len(sentences)
    base_shape = (len(membership), 2, n_readers)
    # One matrix product pools any set of per-reader, per-sentence sufficient statistics.
    selectors = np.stack([membership == 0, membership == 1], axis=1)
    selectors = selectors.reshape(-1, n_sentences).astype(float)

    data = frame[["subj_nr", "sent_nr", "word_pos", "RT", "surprisal"]].copy()
    data["_reader"] = readers.get_indexer(data["subj_nr"])
    data["_sentence"] = sentences.get_indexer(data["sent_nr"])
    data = data[(data["_reader"] >= 0) & (data["_sentence"] >= 0)]
    if data.duplicated(["_reader", "_sentence", "word_pos"]).any():
        raise ValueError("Duplicate reader/sentence/position. Resolve repeat presentations before fitting.")
    data = data.loc[data["RT"].gt(100) & data["RT"].lt(3000)]
    if adjusted:
        features = _stimulus_features(frame if stimuli is None else stimuli)
        data = data.merge(features, on=TOKEN_KEY, how="left", validate="many_to_one")
        if data[["length", "frequency", "relative", "final"]].isna().any().any():
            raise ValueError("Incomplete stimulus inventory.")
    data = data.sort_values(["_reader", "_sentence", "word_pos"])
    groups = (data["_reader"] * n_sentences + data["_sentence"]).to_numpy(dtype=np.int64)
    pos = data["word_pos"].to_numpy(dtype=float)
    if not np.isfinite(pos).all() or not np.array_equal(pos, pos.astype(np.int64)):
        raise ValueError("Word positions must be finite integers.")
    pos = pos.astype(np.int64)
    s = data["surprisal"].to_numpy(dtype=float)
    rt = data["RT"].to_numpy(dtype=float)
    if transform == "log":
        rt = np.log(rt)

    def pool(group_ids, *values):
        cols = [np.bincount(group_ids, weights=v, minlength=n_readers*n_sentences)
                for v in values]
        cells = np.stack(cols, axis=-1).reshape(n_readers, n_sentences, len(cols))
        cells = np.ascontiguousarray(cells.transpose(1, 0, 2))
        sums = selectors @ cells.reshape(n_sentences, -1)
        return sums.reshape(*base_shape, len(cols))

    if not adjusted:
        finite = np.isfinite(s)
        total, sx, sxx = np.moveaxis(pool(groups[finite], None, s[finite], s[finite]**2), -1, 0)
        with np.errstate(divide="ignore", invalid="ignore"):
            var = sxx / total - (sx / total)**2
        # Remove round-off variances for a constant or effectively constant predictor.
        var_ok = var > 64*np.finfo(float).eps * np.maximum(1, sxx/np.maximum(total, 1))
    else:
        length, relative, frequency, final = data[["length", "relative", "frequency", "final"]].to_numpy(dtype=float).T

    counts = np.zeros((*base_shape, 3), dtype=np.int64)
    slopes = np.full((*base_shape, 3), np.nan)
    for lag in range(3):
        initial, shifted = _aligned_indices(groups, pos, lag, mode != "retained")
        finite = np.isfinite(s[initial])
        initial, shifted = initial[finite], shifted[finite]
        g, x, y = groups[initial], s[initial], rt[shifted]
        if not adjusted:
            n, xsum, ysum, xysum = np.moveaxis(pool(g, None, x, y, x*y), -1, 0)
            with np.errstate(divide="ignore", invalid="ignore"):
                cov = xysum/n - (xsum/n)*(ysum/n)
                slopes[...,lag] = np.where((n >= min_pairs) & var_ok, cov/var, np.nan)
        else:
            # Intercept, two lengths, two relative positions, final-word indicator,
            # two log corpus frequencies. Both focal and response indices are explicit.
            z = np.stack([np.ones(len(x)), length[initial], length[shifted],
                          relative[initial], relative[shifted], final[shifted],
                          frequency[initial], frequency[shifted]], axis=-1)
            size = z.shape[1]
            tri = np.triu_indices(size)
            products = [z[:,i]*z[:,j] for i,j in zip(*tri)]
            products.extend(z[:,i]*x for i in range(size))
            products.extend(z[:,i]*y for i in range(size))
            stats = pool(g, *products, x*x, x*y)
            gram = np.empty((*base_shape, size, size))
            q = len(tri[0])
            gram[...,tri[0],tri[1]] = stats[...,:q]
            gram[...,tri[1],tri[0]] = stats[...,:q]
            n = gram[...,0,0]
            zx, zy = stats[...,q:q+size], stats[...,q+size:q+2*size]
            xx, xy = stats[...,-2], stats[...,-1]
            # Frisch-Waugh-Lovell projection. The Moore-Penrose inverse handles
            # exactly redundant columns (e.g. focal/response covariates at lag 0).
            inv = np.linalg.pinv(gram, rcond=1e-12, hermitian=True)
            fitted = np.einsum("...ij,...j->...i", inv, zx)
            resid_xx = xx - (zx*fitted).sum(axis=-1)
            resid_xy = xy - (zy*fitted).sum(axis=-1)
            ok = (n >= min_pairs) & (resid_xx > 1e-10*np.maximum(1, xx))
            np.divide(resid_xy, resid_xx, out=slopes[...,lag], where=ok)
        counts[...,lag] = n.astype(np.int64)
    if return_slopes:  # Keep all three measurements for the endpoint comparison.
        return slopes, counts
    return slopes @ CONTRASTS.T, counts

