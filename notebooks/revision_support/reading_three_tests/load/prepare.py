"""Build the load and fixed predictor design without inspecting response times."""
import argparse
import ast
import hashlib
import json
import os
import re
from collections import Counter
from pathlib import Path
from typing import Dict, List, Tuple
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
CORPUS = Path(os.environ.get("NATURAL_STORIES", HERE.parent / "data/naturalstories"))
REFERENCE = Path(os.environ.get("SEMANTIC_TIMING_RELEASE", HERE.parent / "external/release"))
PARSE = Path(os.environ.get("NATURAL_STORIES_PARSE", CORPUS / "dependency_parses/stories-aligned.conllx"))
DEST = Path(os.environ.get("LOAD_RESULT_DIR", HERE))
GROUPS = "secondary_sensitivities/outputs/spr/spr_signed_safe_reader_strata.csv"
PARTITIONS = "outputs/spr/spr_crossfit_partition_registry.csv"


def stim_table():
    words = pd.read_csv(CORPUS / "naturalstories_RTS/all_stories.tok", sep="\t")
    assert not words.duplicated(["item", "zone"]).any()
    stats, lookup, forms = Counter(), {}, {}
    sentence_id = 0
    for block in PARSE.read_text().strip().split("\n\n"):
        sentence_id += 1
        rows = [line.split("\t") for line in block.splitlines()]
        indices = {}
        for row in rows:
            assert len(row) == 10
            match = re.fullmatch(r"TokenId=(\d+)\.(\d+)(?:\.(?:\d+|word))?", row[-1])
            assert match, row
            key = tuple(map(int, match.groups()))
            i = int(row[0])
            assert i not in indices
            indices[i] = key
            forms.setdefault(key, []).append(row[1])
            value = lookup.setdefault(key, [sentence_id, 0])
            assert value[0] == sentence_id, (key, sentence_id, value)
        for row in rows:
            head = int(row[6])
            stats["parse_tokens"] += 1
            if not head:
                stats["root"] += 1
                continue
            if row[7] == "punct":
                stats["punct"] += 1
                continue
            a, b = indices[int(row[0])], indices[head]
            assert a[0] == b[0]
            if a == b:
                stats["same_display_word"] += 1
                continue
            right = max(a, b)
            lookup[right][1] += abs(a[1] - b[1])
            stats["scored_edges"] += 1
    assert set(lookup) == set(zip(words.item, words.zone))
    # Retain the external versioned subtoken-to-word mapping of the original study.
    original = REFERENCE / "notebooks/source/02_SPR_Observer_Separated_Recovery.ipynb"
    assert hashlib.sha256(original.read_bytes()).hexdigest() == "3213d21db4640aee14cc8cb6e7fae9c4c85e3e2f4bfe3fb341b0827cc898d00b"
    cells = json.loads(original.read_text())["cells"]
    source = next("".join(c["source"]) for c in cells if "def compute_word_surprisal_table" in "".join(c["source"]))
    names = {"_edit_distance_leq1", "align_story_display_to_gpt", "compute_word_surprisal_table"}
    definitions = [node for node in ast.parse(source).body if isinstance(node, ast.FunctionDef) and node.name in names]
    namespace = dict(np=np, pd=pd, List=List, Tuple=Tuple, Dict=Dict)
    exec(compile(ast.Module(definitions, type_ignores=[]), str(original), "exec"), namespace)
    tokens = pd.read_csv(CORPUS / "probs/all_stories_gpt3.csv")
    scores, _, _ = namespace["compute_word_surprisal_table"](words, tokens)
    words = words.merge(scores[["item", "zone", "surprisal"]], on=["item","zone"], validate="one_to_one")
    words[["sentence","distance"]] = [lookup[(i,z)] for i,z in zip(words.item,words.zone)]
    # Independently check the word strings against the provided alignment. Penn quote forms map to ".
    def normalize(form):
        for a, b in [("``", '"'), ("''", '"'), ("-LRB-", "("), ("-RRB-", ")")]:
            form = form.replace(a,b)
        return form.replace('"', "'").lower()
    mismatch = [(i,z,w,"".join(forms[i,z])) for i,z,w in zip(words.item,words.zone,words.word)
                if normalize(w)!=normalize("".join(forms[i,z]))]
    freq = words.word.str.casefold().value_counts()
    by = words.groupby("sentence").zone
    rel = (words.zone-by.transform("min"))/(by.transform("max")-by.transform("min")).clip(lower=1)
    words["final"] = (words.zone==by.transform("max")).astype(float)
    for k, v in {"s":words.surprisal, "load":np.log1p(words.distance), "length":words.word.str.len().astype(float),
                 "frequency":np.log(words.word.str.casefold().map(freq)), "relative":rel}.items():
        words[k] = (v-v.mean())/v.std(ddof=0)
    words["interaction"] = words.s * words.load
    words["word_index"] = np.arange(len(words))
    stats.update(sentences=sentence_id, displayed_words=len(words), multiple_parse_tokens=sum(len(x)>1 for x in forms.values()),
                 distinct_displays_with_nonzero_load=int(words.distance.gt(0).sum()), lexical_mismatches=len(mismatch))
    assert mismatch == [(2, 749, "peaked", "peeked")], mismatch
    return words, dict(stats), mismatch


def quant(a):
    return [float(x) for x in np.quantile(a,[0, .1, .5, .9, 1])]


def make_cache():
    words, audit, mismatch = stim_table()
    words.to_csv(DEST/"stimuli.tsv", sep="\t",index=False)
    # Published files already include only valid processed responses (100-3000 ms).
    # Use just the availability keys throughout preparation; never read response values.
    readers = sorted(pd.read_csv(REFERENCE/GROUPS).iloc[0].readers.split("|"))
    records = pd.read_csv(CORPUS/"naturalstories_RTS/processed_RTs.tsv", sep="\t", usecols=["WorkerId","item","zone"])
    records = records[records.WorkerId.isin(readers)].merge(words, on=["item","zone"], validate="many_to_one")
    records = records.sort_values(["WorkerId","item","zone"]).reset_index(drop=True)
    assert not records.duplicated(["WorkerId","item","zone"]).any()
    rows = np.arange(len(records))
    reader = np.searchsorted(readers, records.WorkerId)
    story = records.item.to_numpy()-1
    group = reader*10+story
    code = group*10000+records.zone.to_numpy()
    assert np.all(np.diff(code)>0)
    part = pd.read_csv(REFERENCE/PARTITIONS).query("partition_id != 'P001'")
    A = np.array([[str(i) in a.split("|") for i in range(1,11)] for a in part.stories_a])
    assignment = np.stack([A,~A],axis=1).astype(float)
    totals = np.bincount(group,minlength=len(readers)*10).reshape(len(readers),10)
    np.savez(DEST/"layout.npz",reader=reader,story=story,word_index=records.word_index,zone=records.zone,
             readers=readers,assign=assignment,counts=totals)
    support = {}
    details = {}
    valid = np.ones(len(readers),bool)
    for lag in (0,1,2):
        rhs = np.searchsorted(code,code+lag)
        a=rows[rhs<len(code)]
        b=rhs[a]
        use=(code[b]==code[a]+lag)&(records.sentence.to_numpy()[a]==records.sentence.to_numpy()[b])&np.isfinite(records.s.to_numpy()[a])
        a,b=a[use],b[use]
        g=group[a]
        names=["s","load","interaction","length","frequency","relative"]
        X=records[names].to_numpy(dtype=float)[a]
        extras=["final"] if lag==0 else ["length","frequency","relative","final"]
        X=np.column_stack([X, records[extras].to_numpy(dtype=float)[b]])
        groupn = np.bincount(g,minlength=len(readers)*10)
        xx=np.zeros((len(readers)*10,X.shape[1],X.shape[1]))
        for ix in range(len(readers)*10):
            lo,hi=np.searchsorted(g,[ix,ix+1])
            if hi>lo:
                x=X[lo:hi]
                x-=x.mean(axis=0)
                xx[ix]=x.T@x
        xx=xx.reshape(len(readers),10,X.shape[1],X.shape[1])
        gram=np.einsum("pht,ntij->phnij",assignment,xx)
        inv=np.linalg.pinv(gram,hermitian=True,rcond=1e-10)
        eig=np.linalg.eigvalsh(gram)
        size=np.einsum("pht,nt->phn",assignment,groupn.reshape(len(readers),10))
        nz=np.bincount(g,weights=records.distance.to_numpy()[a]>0,minlength=len(readers)*10)
        nz=np.einsum("pht,nt->phn",assignment,nz.reshape(len(readers),10))
        positive = (eig[...,0]>1e-10*eig[...,-1])
        partial=1/(inv[...,2,2]*gram[...,2,2])
        eligible=(size>=100 if lag==2 else size>0) & (partial>1e-10)
        # Verify the target and its two main effects are identified if nuisance columns are collinear.
        projector=inv@gram
        identified=np.max(abs(projector[...,:3,:]-np.eye(X.shape[1])[:3]),axis=(-1,-2))<1e-6
        valid &= (eligible&identified).all(axis=(0,1))
        details[lag] = (size, nz, partial, positive, eig)
        support[lag]=dict(pair_counts=quant(size),nonzero_load_pairs=quant(nz),unique_interaction_variance_fraction_identifiable=quant(partial[identified]),
                          full_rank_fraction=float(positive.mean()),gram_condition=quant(eig[...,-1]/np.maximum(eig[...,0],1e-12)),
                          unidentifiable_cells=int((~identified).sum()))
        np.savez(DEST/f"design_{lag}.npz",a=a,b=b,g=g,X=X,inv3=inv[...,:3,:])
    for lag,(size,nz,partial,positive,eig) in details.items():
        support[lag]["eligible"] = dict(pair_counts=quant(size[:,:,valid]),nonzero_load_pairs=quant(nz[:,:,valid]),
                         unique_interaction_variance_fraction=quant(partial[:,:,valid]),full_rank_fraction=float(positive[:,:,valid].mean()),
                         gram_condition=quant(eig[:,:,valid,-1]/eig[:,:,valid,0]))
    np.save(DEST/"valid.npy",valid)
    audit.update(available_mask_rows=len(records),eligible_readers=int(valid.sum()),registered_readers=len(readers),per_lag=support,word_string_differences=mismatch)
    (DEST/"support.json").write_text(json.dumps(audit,indent=2,default=int))
    print(json.dumps({k:v for k,v in audit.items() if k!="word_string_differences"},indent=2))
    return audit


if __name__=="__main__":
    make_cache()
