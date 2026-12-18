"""Rounded manuscript locks and saved table checks, independent of raw inputs."""
import json
import numpy as np
from tables import REFERENCE,ROOT,panels


def check(key,number):
    d = json.loads((REFERENCE/(key+'.json')).read_text())
    notebook = next((ROOT/'notebooks/executed').glob(number+'_*.ipynb'))
    text = ''.join(''.join(o.get('text','')) for c in json.loads(notebook.read_bytes())['cells']
                   for o in c.get('outputs',[]))
    for panel in panels(key,d):
        if panel not in text:
            raise ValueError(f'Notebook {number} table differs from export')
    def lock(actual,expected,digits=3):
        np.testing.assert_array_equal(np.round(actual,digits),expected)
    if key=='neural':
        for k,row in zip(['rectified','unrectified','blink','largest bin'],
                         [[-.137,-.360,.126,6.87],[-.111,-.299,.106,4.31],[.004,-.222,.210,4.92],[.166,-.090,.369,2.71]]):
            v = d[k]
            lock([v['r'],*v['ci']],row[:3])
            lock(v['increase'],row[3],2)
            lock(np.tanh(np.arctanh(v['directions']).mean()),round(v['r'],12),12)
        lock(d['rectified']['sse'],[168.445,180.010])
        t = d['timing']
        lock([t[k][2] for k in ['native','three means','peak first','reverse']],[.393,.396,.445,.453])
        lock(t['minimum'],[.270785,.190137,.230858],6)
        lock(t['maximum'],[.636064,.578969,.608303],6)
    elif key=='reading':
        m = d['middle']
        for k,row in zip(['retained log','retained raw','exact log','adjusted log'],
                         [[14.93,.87,27.65],[9.79,-5.47,19.53],[14.48,.37,27.11],[2.75,-10.17,9.30]]):
            lock(m[k]['joint'],row,2)
            loss = np.array(m[k]['partition_losses'])
            np.testing.assert_allclose(loss[:,:,2],loss[:,:,:2].sum(2))
            gains = 100*(1-loss[:,1]/loss[:,0])
            np.testing.assert_allclose(np.median(gains,0),[m[k][a][0] for a in ('displacement','curvature','joint')])
        lock(m['retained log']['positive'],16)
        lock(m['retained log']['curvature'],[26.07,5.35,44.29],2)
        lock(m['retained log']['displacement'],[-2.86,-9.93,-.65],2)
        w = d['windows']
        lock(w['initial']['log'],[.542,.477,.707])
        lock(w['initial']['raw'],[.451,.287,.618])
        for name,counts,original,adjusted in [
            ('Natural Stories',[526046,11750,94],[[.679,.197,.567],[.597,.102,.508]],
             [[[.476,.366,.574],[.108,-.120,.316],[.381,.247,.497]],
              [[.351,.229,.472],[.023,-.178,.211],[.287,.130,.434]]]),
            ('UCL',[117647,864,54],[[.506,-.147,.343],[.404,-.048,.269]],
             [[[.371,.180,.538],[-.110,-.352,.142],[.134,-.093,.311]],
              [[.277,.095,.467],[.090,-.292,.388],[.204,-.078,.426]]])]:
            v = w[name]
            lock([v['windows'],v['pairs'],*v['readers']],counts)
            for i,scale in enumerate(['log','raw']):
                keys = ['after','before','difference']
                lock([v['original '+scale][k][0] for k in keys],original[i])
                lock([v['adjusted '+scale][k] for k in keys],adjusted[i])
        c = w['Natural Stories']['carry']
        lock(c['versus_zero']+c['versus_others'],[7.55,6.90,.34,.14],2)
    else:
        lock(d['accuracy']+d['rival_access']+d['reporting'],[.7225,.7036,.445,.82097,1,.748],5)
        lock(d['threshold'],.915056,6)
        lock(d['deadline_change'],[.0002965,.0003154],7)
        lock(d['waits'],[[.81,.845],[.63,.91]])
        lock(d['alternative_counts'],[[62,69],[26,82]])
        lock(d['loss_bounds'],[.21,.233])
