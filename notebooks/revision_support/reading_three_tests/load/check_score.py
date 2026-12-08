"""Check the stored sufficient-statistic losses using direct weighted least squares."""
from pathlib import Path
import json
import numpy as np

def check(path):
    data=np.load(path/'scores.npz')
    profile,weights,loss=(data[k] for k in ('profiles','weights','loss'))
    _,_,nr,q=profile.shape
    fold=np.argsort(np.random.default_rng(130).random(nr))%5
    errors=[]
    for j,p in [(0,0),(0,124),(1,33),(83,9),(211,48),(374,78),(499,124)]:
        w=weights[j]
        expected=loss[j,p]
        direct=np.zeros((2,2))
        for direction in range(2):
            row=profile[p,direction];target=profile[p,1-direction,:,-2:]
            x=np.column_stack([np.ones(nr),row])
            for k in range(5):
                train=(fold!=k)&(w>0);test=(fold==k)&(w>0)
                sw=np.sqrt(w[train])[:,None]
                mu=np.average(target[train],axis=0,weights=w[train])
                var=np.average((target[train]-mu)**2,axis=0,weights=w[train])
                for m,features in enumerate([x[:,:-2],x]):
                    beta=np.linalg.lstsq(features[train]*sw,target[train]*sw,rcond=1e-11)[0]
                    diff=features[test]@beta-target[test]
                    direct[m]+=(w[test,None]*diff**2/var).sum(axis=0)
        np.testing.assert_allclose(expected,direct,rtol=1e-8,atol=1e-9)
        errors.append(float(np.max(abs(expected-direct))))
    gain=np.median(1-loss[:,:,1,:].sum(-1)/loss[:,:,0,:].sum(-1),axis=1)
    res=json.loads((path/'results.json').read_text())
    np.testing.assert_allclose(gain[0],res['gain'],rtol=1e-12,atol=1e-12)
    np.testing.assert_allclose(np.quantile(gain[1:],[.025,.975]),res['interval'],rtol=1e-12,atol=1e-12)
    return max(errors),float(gain[0]),res['interval']

if __name__=='__main__':
    import sys
    print(check(Path(sys.argv[1])))
