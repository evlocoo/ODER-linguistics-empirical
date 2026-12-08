"""Synthetic only. Compare 54-reader percentile intervals against exact fresh-reader losses.

Each synthetic reader's latent factor(s) are shared across all six partitions
and both halves. Half-specific measurement noise has correlation .65 between
partitions, and is independent between halves. The covariance matrix of each
new reader is known; its exact expected loss for every original fitted CV
model can therefore be evaluated without a noisy external test sample.
"""
import argparse
from pathlib import Path
import sys
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from rank_ci import _folds, rank_gain_ci


def generate(rng, rank, n=54, partitions=6):
    p=partitions
    true_rank=rank
    loadings=np.zeros((p,2,2,true_rank))
    err=np.zeros((p,2,2,2))
    for i in range(p):
        for half in range(2):
            t=.25 + (i-(p-1)/2)*.1 + half*.35
            rot=np.array([[np.cos(t),-np.sin(t)],[np.sin(t),np.cos(t)]])
            loadings[i,half]=rot[:,:true_rank] @ np.diag([1.3,.9][:true_rank])
            err[i,half]=rot @ np.array([[.86,0],[.17,.78]])
    z=rng.normal(size=(n,true_rank))
    sem=np.einsum('phdr,nr->phnd',loadings,z)
    e=np.sqrt(.65)*rng.normal(size=(1,2,n,2)) + np.sqrt(.35)*rng.normal(size=(p,2,n,2))
    obs=sem+np.einsum('phde,phne->phnd',err,e)
    joint=np.zeros((p,4,4))
    for i in range(p):
        stack=loadings[i].reshape(4,true_rank)
        joint[i]=stack@stack.T
        for j in range(2):
            sl=slice(2*j,2*j+2);joint[i,sl,sl]+=err[i,j]@err[i,j].T
    return obs,joint


def fresh_target(x,S):
    n=x.shape[2];p=len(x)
    loss=np.zeros((p,2))
    for fold_ids in _folds(n, 5, 5):
        for fold in range(5):
            tr=fold_ids!=fold; ne=(~tr).sum()
            for side in [0,1]:
                xi,yi=[slice(2*h,2*h+2) for h in [side,1-side]]
                X,Y=x[:,side,tr,:],x[:,1-side,tr,:]
                mx=X.mean(1);my=Y.mean(1);sx=X.std(1);sy=Y.std(1)
                X=(X-mx[:,None,:])/sx[:,None,:];Y=(Y-my[:,None,:])/sy[:,None,:]
                full=np.linalg.solve(X.swapaxes(-1,-2)@X,X.swapaxes(-1,-2)@Y)
                fitted=X@full
                _,v=np.linalg.eigh(fitted.swapaxes(-1,-2)@fitted)
                v=v[...,-1:]; reduced=full@v@v.swapaxes(-1,-2)
                for j,b in enumerate([full,reduced]):
                    # Standardized prediction residual = raw Y/sy - (X/sx)b + intercept
                    U=np.zeros((p,4,2));U[:,yi,:]=np.eye(2)[None,:,:]/sy[:,:,None]
                    U[:,xi,:]=-b/sx[:,:,None]
                    offset=(mx/sx)[:,None,:]@b-(my/sy)[:,None,:]
                    risk=np.trace(U.swapaxes(-1,-2)@S@U,axis1=-2,axis2=-1)+(offset**2).sum(axis=(1,2))
                    loss[:,j]+=ne*risk
    return np.median(1-loss[:,0]/loss[:,1])


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--runs',type=int,default=100)
    parser.add_argument('--boot',type=int,default=199)
    parser.add_argument('--seed',type=int,default=241121)
    args=parser.parse_args()
    for rank in [1,2]:
        out=[]
        for j in range(args.runs):
            rng=np.random.default_rng(np.random.SeedSequence([args.seed,rank,j]))
            x,cov=generate(rng,rank)
            ci=rank_gain_ci(x,n_boot=args.boot,seed=17_000+j)['rank_one']
            truth=fresh_target(x,cov)
            lo,hi=ci['ci95'];out.append([ci['point'],np.median(ci['draws']),lo,hi,truth,ci['invalid_draw_count']])
        a,b,l,h,t,invalid=np.asarray(out).T
        print('rank',rank,'n runs',len(a),'bootstrap draws',args.boot,
              'avg(point,boot_median,exact_fresh_gain)',np.mean([a,b,t],axis=1),
              'med(boot−point)',np.median(b-a),'avg(boot−point)',np.mean(b-a),
              'conditional_fresh_coverage',( (t>=l)&(t<=h) ).mean(),
              'coverage_of_mean_fresh_riskratio',((t.mean()>=l)&(t.mean()<=h)).mean(),
              'misses(lowAboveTruth,highBelowTruth)',((l>t).sum(),(h<t).sum()),
              'fraction_positive_lower_bound',np.mean(l>0),'median_interval_width',np.median(h-l),
              'invalid',int(invalid.sum()),flush=True)

if __name__=='__main__': main()
