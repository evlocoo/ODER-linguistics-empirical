"""Independent numerical checks of profile estimation and held-out prediction."""
import json
import numpy as np
from score import CONTRAST, LoadDesign, errors
from prepare import DEST

d=LoadDesign()
rng=np.random.default_rng(2107)
y=rng.standard_normal(len(d.reader)) + 5.5
p=d.profiles(y)
eligible=np.flatnonzero(d.valid)
trial_reader=eligible[10]
trial_stories=d.assign[11,1].astype(bool)
coef=[]
for b,g,X,_ in d.lags:
    row=(g//10 == trial_reader) & trial_stories[g%10]
    # Deliberately use a direct row-level fit with explicit story indicators.
    # X is group-centered already; introducing explicit per-story intercepts
    # gives an independent row-level regression against the original y.
    story=g[row]%10
    intercept=(story[:,None]==np.unique(story)).astype(float)
    fit=np.linalg.lstsq(np.column_stack([X[row],intercept]),y[b[row]],rcond=None)[0]
    coef.append(fit[:3])
coef=np.array(coef).T
np.testing.assert_allclose(p[11,1,10,-2:],coef[2]@CONTRAST.T,atol=1e-11)
np.testing.assert_allclose(p[11,1,10,4:7],coef[1],atol=1e-11)
n=p.shape[2]
w=np.stack([np.ones(n),rng.multinomial(n,np.ones(n)/n)])
actual=errors(p[11:12],w)[:,0]
folds=np.argsort(np.random.default_rng(130).random(n))%5
expected=np.zeros_like(actual)
for b,counts in enumerate(w):
    for k in range(5):
        train=(folds!=k) & (counts>0)
        test=(folds==k) & (counts>0)
        for h in [0,1]:
            y=p[11,1-h,:,-2:]
            m=np.average(y[train],axis=0,weights=counts[train])
            sd=np.sqrt(np.average((y[train]-m)**2,axis=0,weights=counts[train]))
            for i,dim in enumerate([7,9]):
                x=np.column_stack([np.ones(n),p[11,h,:,:dim]])
                # A direct weighted least-squares fit to unscaled raw features.
                ww=np.sqrt(counts[train,None])
                fit=np.linalg.lstsq(x[train]*ww,y[train]*ww,rcond=None)[0]
                err=((x[test]@fit-y[test])/sd)**2
                expected[b,i]+=(counts[test,None]*err).sum(axis=0)
np.testing.assert_allclose(expected,actual,rtol=5e-8,atol=5e-8)
report=dict(eligible=int(n),verified_profile_direct=True,verified_ols_and_weighted_refit=True,
            max_abs_direct_loss_difference=float(np.max(abs(expected-actual))))
(DEST/"verification.json").write_text(json.dumps(report,indent=2)+"\n")
print(report)
