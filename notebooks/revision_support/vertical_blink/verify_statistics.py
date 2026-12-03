from pathlib import Path
import csv
from collections import defaultdict
import json
import numpy as np
p=Path(__file__).resolve().parent
subjects=[f'sub-{j:03}' for j in range(1,41)]
def rows_for(file):
    with file.open() as io: return list(csv.DictReader(io))
scores={}
for kind in ('uncorrected','corrected'):
    rows=rows_for(p/'results'/f'{kind}.csv')
    assert len(rows)==160
    lookup={(r['subject'],r['half'],r['resolution']):r for r in rows}
    assert len(lookup)==160
    for res in ('native','3'):
        Y=[]
        for sub in subjects:
            a,b=[lookup[sub,half,res] for half in 'AB']
            Y.append([float(a['peak_latency']),float(b['late_minus_early_mean']),
                      float(b['peak_latency']),float(a['late_minus_early_mean'])])
        scores[kind,res]=np.array(Y)
bs=defaultdict(list)
for r in rows_for(p/'reference'/'bootstrap_draws.csv'):
    bs[int(r['iteration'])].append((int(r['draw_position']),subjects.index(r['subject'])))
assert set(bs)==set(range(2000));assert all(sorted(pos for pos,_ in row)==list(range(40)) for row in bs.values())
ids=np.stack([np.arange(40),*[np.array([v for _,v in sorted(bs[i])]) for i in range(2000)]])
def summarize(Y):
    cols=[]
    for draw in ids:
        v=np.corrcoef(Y[draw].T); ab=v[0,1];ba=v[2,3]; z=(np.arctanh(ab)+np.arctanh(ba))/2
        cols.append([ab,ba,z,np.tanh(z)])
    return np.array(cols)
def report(t):
    assert np.isfinite(t).all()
    return t[0],np.percentile(t[1:],[2.5,97.5],axis=0)
vals={k:summarize(v) for k,v in scores.items()}
for res in ('native','3'):
    vals['corrected_minus_uncorrected',res]=vals['corrected',res]-vals['uncorrected',res]
# Check the published JSON only after obtaining and printing the independent values.
for k,v in vals.items():
    est,ci=report(v);print(k,est,ci)
summary=json.load(open(p/'results'/'paired_results.json'))
tested=0; max_error=0
def compare(v,entries):
    global tested,max_error
    est,ci=report(v)
    for j,key in enumerate(entries):
        expected=np.r_[key['estimate'],key['ci95']]
        observed=np.r_[est[j],ci[:,j]]
        max_error=max(max_error,np.abs(observed-expected).max());tested+=len(observed)
        np.testing.assert_allclose(observed,expected,rtol=0,atol=2e-12)
for (kind,res),v in vals.items():
    compare(v,[summary[kind][res][key] for key in ('A_timing_B_localization_r','B_timing_A_localization_r','symmetric_z','symmetric_r')])
for kind in ('uncorrected','corrected','corrected_minus_uncorrected'):
    d=vals[kind,'native'][:,[2]]-vals[kind,'3'][:,[2]]
    print(kind,'native-3 z',report(d))
    compare(d,[summary[kind]['native_minus_3_z']])
print(tested, max_error)
