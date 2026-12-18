"""Held-out prediction with both endpoints known (Appendix J.5)."""
import csv
from pathlib import Path
import sys
import numpy as np
import pandas as pd

SUPPORT = Path(__file__).resolve().parents[1]
ROOT = SUPPORT.parents[1]
sys.path.insert(0, str(SUPPORT/'ucl'))
from profiles import build_profiles, CONTRASTS
from models import fold_ids


def cohort():
    folder = SUPPORT/'ucl/inputs'
    rt = pd.read_csv(folder/'selfpacedreading.RT.txt', sep='\t', quoting=csv.QUOTE_NONE,
                     usecols=['subj_nr','sent_nr','word_pos','word','RT'], keep_default_na=False)
    rt['RT'] = pd.to_numeric(rt.RT, errors='coerce')
    meta = pd.read_csv(folder/'selfpacedreading.subj.txt', sep='\t')
    keys = ['sent_nr','word_pos','word']
    pred = pd.read_csv(folder/'predictors.tsv', sep='\t', keep_default_na=False)
    data = rt.merge(pred[keys+['surprisal']], on=keys, validate='many_to_one')
    assert len(data) == len(rt) and np.isfinite(data.surprisal).all()
    folds = pd.read_csv(SUPPORT/'ucl/output/sentence_splits.csv').set_index('sent_nr')
    readers = np.sort(meta.loc[(meta.correct >= .8) & (meta.age_en == 0),'subj_nr'])
    ids, sides = folds.index.to_numpy(), folds.to_numpy().T
    assert set(ids) == set(data.sent_nr) and len(set(ids)) == len(ids)
    assert sides.shape[0] == 16 and set(np.unique(sides)) == {0,1}
    slopes = {}
    keep = np.ones(len(readers), bool)
    for mode, scale in [('retained','log'),('retained','raw'),('exact','log'),('adjusted','log')]:
        b, n = build_profiles(data, sides, ids, readers, mode=mode, transform=scale, return_slopes=True)
        slopes[mode+' '+scale] = b
        keep &= (n[...,2] >= 100).all((0,1)) & np.isfinite(b).all((0,1,3))
    readers = readers[keep]
    assert len(readers) == 54
    data = data[data.subj_nr.isin(readers) & data.RT.gt(100) & data.RT.lt(3000)].copy()
    data['log'] = np.log(data.RT)
    def pool(field):
        matrix = data.pivot_table(index='sent_nr',columns='subj_nr',values='log',aggfunc=field)
        return np.stack([sides == k for k in range(2)],1) @ matrix.reindex(index=ids,columns=readers).fillna(0).to_numpy()
    pace = pool('sum') / pool('count')
    np.testing.assert_allclose(pace[0,0], data[data.sent_nr.isin(ids[sides[0]==0])].groupby('subj_nr').log.mean())
    return data, readers, ids, sides, pace, {k:v[:,:,keep] for k,v in slopes.items()}


def compare(b, pace, weights):
    # Center and rescale input columns for numerical conditioning. With an
    # intercept this fixed change of units leaves every OLS prediction intact.
    x = np.stack([pace-6, b[...,0], b[...,2], b[...,1]], -1)
    x = np.concatenate([np.ones_like(x[...,:1]),x],-1).reshape(32,54,5)
    y = (b[:,::-1] @ CONTRASTS.T).reshape(32,54,2)
    loss = np.zeros((len(weights),32,2,2))
    for rep, assignment in enumerate(fold_ids(54)):
        for f in range(5):
            test = assignment == f
            train = ~test
            assert not np.any(train & test) and train.sum() + test.sum() == 54
            z = np.concatenate([x,y],-1)
            outer = z[:,train,:,None]*z[:,train,None,:]
            gram = (weights[:,train] @ outer.transpose(1,0,2,3).reshape(train.sum(),-1)).reshape(len(weights),32,7,7)
            means = gram[:,:,0,5:] / gram[:,:,0,:1]
            var = gram.diagonal(axis1=-2,axis2=-1)[:,:,5:]/gram[:,:,0,:1] - means**2
            assert (var>0).all()
            for model, d in enumerate((4,5)):
                beta = np.linalg.solve(gram[:,:,:d,:d],gram[:,:,:d,5:])
                errors = (x[:,test,:d] @ beta - y[:,test])**2
                loss[:,:,model] += np.einsum('bpnc,bn->bpc',errors,weights[:,test])/var
                if rep == f == 0:
                    # Independent literal replication of a bootstrap sample.
                    for i in (0,1,499):
                        tr = np.repeat(np.flatnonzero(train),weights[i,train])
                        te = np.repeat(np.flatnonzero(test),weights[i,test])
                        coef = np.linalg.lstsq(x[0,tr,:d],y[0,tr],rcond=None)[0]
                        direct = ((x[0,te,:d]@coef-y[0,te])**2).sum(0)/y[0,tr].var(0)
                        np.testing.assert_allclose(direct,loss[i,0,model],rtol=1e-8)
    loss = loss.reshape(len(weights),16,2,2,2).sum(2)
    loss = np.concatenate([loss,loss.sum(-1,keepdims=True)],-1)
    gains = 100*(1-loss[:,:,1]/loss[:,:,0])
    summary = np.median(gains,axis=1)
    return dict(zip(['displacement','curvature','joint'],np.vstack([summary[0],np.percentile(summary[1:],[2.5,97.5],axis=0)]).T.tolist()),
                positive=int((gains[0,:,2]>0).sum()), partition_losses=loss[0].tolist())


def calculate(data):
    weights = np.vstack([np.ones(54,int),np.random.default_rng(20261121).multinomial(54,np.full(54,1/54),499)])
    return {name:compare(b,data[4],weights) for name,b in data[5].items()}

