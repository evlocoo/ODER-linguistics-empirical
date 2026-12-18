"""Exact peak timing and finite rearrangements, Appendix D.18."""
from itertools import permutations
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
CELLS = ((308,375),(376,389),(390,443),(444,512))


def fisher(r):
    return np.tanh(np.arctanh(r).mean(axis=0))


def paired(t,l):
    r = [np.corrcoef(a,b)[0,1] for a,b in zip(t,l[::-1])]
    return [*r, fisher(r)]


def residual(t,l,g,weights):
    # Subtract within-category means anew for each resampled cohort.
    result = []
    sse = np.zeros(2)
    for x,y,c in zip(t,l[::-1],g):
        products = np.zeros((len(weights),3))
        design = np.eye(3)[c]
        for k in range(3):
            subset = c==k
            w = weights[:,subset]
            a,b = x[subset],y[subset]
            a,b = a-a.mean(),b-b.mean()
            n = w.sum(1).clip(min=1)
            sx,sy = w@a,w@b
            products += np.stack([w@(a*a)-sx*sx/n,w@(a*b)-sx*sy/n,w@(b*b)-sy*sy/n],1)
        xx,xy,yy = products.T
        result.append(xy/np.sqrt(xx*yy))
        for i in range(len(x)):
            train = np.arange(len(x))!=i
            assert design[train].sum(0).min()>0
            for j,z in enumerate([design,np.column_stack([design,x])]):
                beta = np.linalg.lstsq(z[train],y[train],rcond=None)[0]
                sse[j] += (y[i]-z[i]@beta)**2
    r = fisher(result)
    return dict(directions=np.array(result)[:,0].tolist(),r=r[0],ci=np.percentile(r[1:],[2.5,97.5]).tolist(),
                sse=sse.tolist(),increase=100*(sse[1]/sse[0]-1))


def assign(times, scores, rule, lo, hi):
    if rule=='reverse':
        return lo+hi-times
    result = times.copy()
    order = np.argsort(scores,kind='stable')
    result[order] = np.sort(times)[::1 if rule=='maximum' else -1]
    return result


def exhaustive():
    rng = np.random.default_rng(421)
    for n in range(2,8):
        times = rng.integers(308,376,n)
        scores = rng.integers(-3,4,n)
        brute = np.array(list(permutations(times))) @ scores
        for rule,expected in [('minimum',brute.min()),('maximum',brute.max())]:
            assert assign(times,scores,rule,308,375) @ scores == expected


def rearrange(t,l,flat,coarse):
    indices = np.rint(t*1.024).astype(int)
    np.testing.assert_allclose(indices/1.024,t)
    assert flat.sum()==2 and indices.min()>=308 and indices.max()<=512
    out = {'native':paired(t,l),'three means':paired(*coarse),'peak first':paired(np.digitize(indices,[376,444]),l)}
    for rule in ('reverse','minimum','maximum'):
        moved = indices.copy()
        for half in range(2):
            for lo,hi in CELLS:
                select = (indices[half]>=lo)&(indices[half]<=hi)&~flat[half]
                old = indices[half,select]
                new = assign(old,l[1-half,select],rule,lo,hi)
                if rule!='reverse':
                    np.testing.assert_array_equal(np.sort(old),np.sort(new))
                moved[half,select] = new
                for a,b in zip(old,new):
                    # Verify the actual sample-index permutation. Each indicator
                    # must remain fixed, which proves invariance for any waveform.
                    lattice = np.arange(308,513)
                    perm = lattice.copy()
                    if rule=='reverse':
                        for start,end in CELLS:
                            perm[start-308:end-307] = np.arange(end,start-1,-1)
                    else:
                        perm[[a-308,b-308]] = [b,a]
                    assert perm[b-308]==a and np.array_equal(np.sort(perm),lattice)
                    for cut in (376,390,444):
                        np.testing.assert_array_equal(perm<cut,lattice<cut)
        np.testing.assert_array_equal(moved[flat],indices[flat])
        np.testing.assert_array_equal(np.digitize(moved,[376,444]),np.digitize(indices,[376,444]))
        out[rule] = paired(moved,l)
    return out


def calculate():
    exhaustive()
    weights = np.vstack([np.ones(40),np.random.default_rng(421).multinomial(40,np.full(40,1/40),49999)])
    out = {}
    for label,file in [('rectified','outputs/phase3/erp_phase3_resolution_subject_metrics.csv'),
                       ('unrectified','secondary_sensitivities/outputs/erp/erp_unrectified_resolution_subject_metrics.csv'),
                       ('blink','notebooks/revision_support/vertical_blink/results/corrected.csv')]:
        df = pd.read_csv(ROOT/file)
        def matrix(column,res='native'):
            m = df[df.resolution==res].pivot(index='half',columns='subject',values=column)
            assert list(m.index)==['A','B'] and list(m.columns)==[f'sub-{i:03}' for i in range(1,41)]
            assert np.isfinite(m.values).all()
            return m.to_numpy()
        t,l = matrix('peak_latency'),matrix('late_minus_early_mean')
        out[label] = residual(t,l,np.digitize(t,[1100/3,1300/3]),weights)
        if label=='rectified':
            bt,bl = matrix('peak_latency','3'),matrix('late_minus_early_mean','3')
            out['largest bin'] = residual(t,l,np.digitize(bt,[1100/3,1300/3]),weights)
            ties = matrix('peak_tie_count')
            assert set(np.unique(ties))=={1,205}
            out['timing'] = rearrange(t,l,ties==205,(bt,bl))
    return out
