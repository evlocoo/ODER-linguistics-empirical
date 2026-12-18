"""Compare full exports, then format compact tables for the reading copies."""
import json
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
REFERENCE = ROOT/'outputs/timing'


def compare(actual, expected):
    if isinstance(expected,dict):
        if actual.keys()!=expected.keys():
            raise ValueError('Unexpected output fields')
        return sum(compare(actual[k],v) for k,v in expected.items())
    a,b = np.asarray(actual),np.asarray(expected)
    if a.shape!=b.shape or not np.isfinite(a).all():
        raise ValueError('Invalid result shape or nonfinite estimate')
    np.testing.assert_allclose(a,b,atol=1e-8,rtol=1e-8)
    return a.size


def checked(key, result):
    if not __debug__:
        raise RuntimeError('Scientific checks require normal Python execution')
    count = compare(result,json.loads((REFERENCE/(key+'.json')).read_text()))
    folder = ROOT/'notebooks/reproduced/timing'
    folder.mkdir(exist_ok=True,parents=True)
    (folder/(key+'.json')).write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    print(f'{key}: {count} numerical values matched')
    return result


def ci(x, digits=3):
    a,b,c = x
    return f'{a:.{digits}f} [{b:.{digits}f}, {c:.{digits}f}]'


def panels(key,d):
    if key=='neural':
        rows = ['Grouping         A to B   B to A   Combined r [95% CI]     SSE group  SSE + time  Increase']
        for name in ['rectified','unrectified','blink','largest bin']:
            v = d[name]
            a,b = v['directions']
            s,t = v['sse']
            rows.append(f"{name:15} {a:7.3f}  {b:7.3f}   {ci([v['r'],*v['ci']]):24}{s:8.3f}   {t:9.3f}    {v['increase']:.2f}%")
        timing = ['Record          A to B     B to A   Combined r']
        for name in ['native','three means','peak first','reverse','minimum','maximum']:
            a,b,r = d['timing'][name]
            timing.append(f'{name:12} {a:10.6f} {b:10.6f} {r:12.6f}')
        return ['\n'.join(rows),'\n'.join(timing)]
    if key=='reading':
        rows = ['Input             Joint gain (%)         Displacement (%)        Curvature (%)']
        for name in ['retained log','retained raw','exact log','adjusted log']:
            v = d['middle'][name]
            rows.append(f'{name:16} '+''.join(f'{ci(v[k],2):24}' for k in ['joint','displacement','curvature']).rstrip())
        w = d['windows']
        matched = [f"Initial downstream, log {ci(w['initial']['log'])}, raw {ci(w['initial']['raw'])}"]
        for name in ['Natural Stories','UCL']:
            v = w[name]
            matched.extend([f"\n{name}: {v['windows']:,} windows, {v['pairs']:,} eligible pairs, {v['readers'][0]} readers per split",
                            'Specification   After                   Before                  Difference'])
            for spec in ['original log','original raw','adjusted log','adjusted raw']:
                matched.append(f'{spec:15} '+''.join(f'{ci(v[spec][k]):24}' for k in ['after','before','difference']).rstrip())
        c = w['Natural Stories']['carry']
        carry = [f"Eligible readers per split: {c['readers'][0]} to {c['readers'][1]}",'Error reduction (%)     Log     Raw']
        for label,k in [('Versus zero','versus_zero'),('Versus other readers','versus_others')]:
            a,b = c[k]
            carry.append(f'{label:21} {a:5.2f}   {b:5.2f}')
        return ['\n'.join(rows),'\n'.join(matched),'\n'.join(carry)]
    rows = ['                               Immediate   Delayed']
    for label,k in [('Choice accuracy','accuracy'),('Acquisition-only access','rival_access'),('Report given access','reporting')]:
        a,b = d[k]
        rows.append(f'{label:30} {a:8.2%}   {b:8.2%}')
    a,b = d['deadline_change']
    rows += [f"Reporting advantage retained at equality: {d['threshold']:.4%}",
             f'Delayed minus immediate on-time success (points): choice {100*a:.5f}, simulation {100*b:.5f}',
             f"Single-probe equalities checked: {d['accuracy_checks']}"]
    waits = ['Preparation   Wait A    Wait B    A minus B (points)']
    for label,(a,b) in zip(['Weak','Strong'],zip(*d['waits'])):
        waits.append(f'{label:12} {a:7.1%}   {b:7.1%}   {100*(a-b):+6.1f}')
    a,b = d['loss_bounds']
    waits += [f"Alternative access counts per 100 (weak, strong): {d['alternative_counts']}",
              f"Maximum strong start: {d['max_initial_strong']:.0%}. Minimum initial gap: {d['min_initial_gap']:.0%}.",
              f"Finite feasibility comparisons: {d['finite_checks']}",
              f"Minimum loss: {a:.1%} of strong trials, {b:.1%} of initially possessing trials"]
    return ['\n'.join(rows),'\n'.join(waits)]
