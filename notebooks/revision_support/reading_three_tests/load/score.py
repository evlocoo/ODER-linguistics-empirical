"""Reader- and story-disjoint prediction of the load-by-surprisal timing contrast."""
import json
import os
from pathlib import Path
import numpy as np
import pandas as pd
from prepare import CORPUS, DEST

CONTRAST = np.array([[-1.,0,1],[1.,-2,1]]) / np.sqrt([[2.],[6.]])

class LoadDesign:
    """Recover profiles from one log time per observed reader-word in layout order."""
    def __init__(self, path=DEST):
        path=Path(path)
        with np.load(path/"layout.npz") as z:
            self.reader=z["reader"]; self.story=z["story"]; self.readers=z["readers"]; self.zone=z["zone"]
            self.assign=z["assign"]; self.counts=z["counts"]
        self.valid=np.load(path/"valid.npy")
        self.lags=[]
        for lag in range(3):
            with np.load(path/f"design_{lag}.npz") as z:
                self.lags.append((z["b"],z["g"],z["X"],z["inv3"]))

    def profiles(self,y):
        y=np.ascontiguousarray(y,dtype=float)
        assert y.shape==self.reader.shape and np.isfinite(y).all()
        n=len(self.readers)
        coeff=[]
        for b,g,X,inv in self.lags:
            # X is centered separately within each observed reader and story. Thus X'Y
            # already estimates the within-story covariance, even with raw outcome Y.
            xy=np.stack([np.bincount(g,weights=col*y[b],minlength=n*10) for col in X.T],axis=-1).reshape(n,10,-1)
            xy=np.einsum("pht,ntk->phnk",self.assign,xy)
            coeff.append(np.einsum("phnij,phnj->phni",inv,xy))
        coef=np.stack(coeff,axis=-1)
        totals=np.bincount(self.reader*10+self.story,weights=y,minlength=n*10).reshape(n,10)
        mean=(np.einsum("pht,nt->phn",self.assign,totals) /
              np.einsum("pht,nt->phn",self.assign,self.counts))
        profile=np.concatenate([mean[...,None],coef[...,0,:]@CONTRAST.T,
                                coef[...,2,:].mean(axis=-1,keepdims=True),coef[...,1,:],
                                coef[...,2,:]@CONTRAST.T],axis=-1)
        return profile[:,:,self.valid]

    def real_data(self):
        raw=pd.read_csv(CORPUS/"naturalstories_RTS/processed_RTs.tsv",sep="\t",usecols=["WorkerId","item","zone","RT"])
        raw=raw[raw.WorkerId.isin(self.readers)].sort_values(["WorkerId","item","zone"])
        assert np.array_equal(self.readers[self.reader],raw.WorkerId)
        assert np.array_equal(self.story+1,raw.item) and np.array_equal(self.zone,raw.zone)
        assert raw.RT.between(80,3000).all()
        return np.log(raw.RT.to_numpy())


def errors(p, weights):
    # Last profile columns are source interaction D,C; last two design columns are targets.
    part,half,n,d=p.shape
    d+=3
    source=np.concatenate([np.ones((*p.shape[:3],1)),p.copy(),p[:,::-1,:,-2:]],axis=-1)
    # Fixed unit conversion (intercept and all predictions invariant). This avoids
    # subtractive cancellation in Gram matrices for small log-time interaction slopes.
    source[...,1]-=5.6
    source[...,2:]*=100.
    i,j=np.triu_indices(d)
    bank=(source[...,i]*source[...,j]).transpose(2,0,1,3).reshape(n,-1)
    f=np.argsort(np.random.default_rng(130).random(n))%5
    def gram(w):
        q=(w@bank).reshape(len(w),part,half,len(i))
        full=np.empty((*q.shape[:-1],d,d))
        full[...,i,j]=q
        full[...,j,i]=q
        return full
    result=[]
    for lo in range(0,len(weights),6):
        w=weights[lo:lo+6]
        total=gram(w)
        loss=np.zeros((len(w),part,2,2))
        for k in range(5):
            te=gram(w*(f==k))
            tr=total-te
            den=tr[...,0,0,None]
            var=np.diagonal(tr[...,-2:,-2:],axis1=-2,axis2=-1)/den-(tr[...,0,-2:]/den)**2
            assert (var>0).all()
            for m,size in enumerate([d-4,d-2]):
                G=tr[...,:size,:size]
                cross=tr[...,:size,-2:]
                # Small singular training configurations are evaluated by their minimum-norm fit.
                coef=np.linalg.pinv(G,hermitian=True,rcond=1e-12)@cross
                tss=np.diagonal(te[...,-2:,-2:],axis1=-2,axis2=-1)
                sq=tss-2*(coef*te[...,:size,-2:]).sum(axis=-2)+(coef*(te[...,:size,:size]@coef)).sum(axis=-2)
                loss[:,:,m]+=(sq/var).sum(axis=2)
        result.append(loss)
    return np.concatenate(result)


def gain(loss):
    total=loss.sum(axis=-1)
    aggregate=np.median(1-total[...,1]/total[...,0],axis=1)
    coord=np.median(1-loss[:,:,1]/loss[:,:,0],axis=1)
    return aggregate,coord


def point(profiles):
    losses=errors(profiles,np.ones((1,profiles.shape[2])))
    return float(gain(losses)[0][0])


def analyze():
    design=LoadDesign()
    assert design.valid.sum()>=30
    profiles=design.profiles(design.real_data())
    n=profiles.shape[2]
    weights=np.vstack([np.ones(n),np.random.default_rng(22721).multinomial(n,np.ones(n)/n,size=499)])
    loss=errors(profiles,weights)
    estimates,coords=gain(loss)
    corr=[]
    for k in (-2,-1):
        xy=profiles[...,k]
        centered=xy-xy.mean(axis=2,keepdims=True)
        corr.append(float(np.median((centered[:,0]*centered[:,1]).sum(axis=1)/
                      np.sqrt((centered[:,0]**2).sum(axis=1)*(centered[:,1]**2).sum(axis=1)))))
    pointloss=loss[0].sum(axis=-1)
    out=dict(readers=n,partitions=len(profiles),folds=5,bootstrap_draws=499,score="median per-partition relative reduction",
             gain=float(estimates[0]),interval=np.quantile(estimates[1:],[.025,.975]).tolist(),
             positive_partitions=int((pointloss[:,1]<pointloss[:,0]).sum()),
             median_standardized_mse_per_coordinate=(np.median(pointloss,axis=0)/(4*n)).tolist(),
             coordinate_gain=coords[0].tolist(),coordinate_interval=np.quantile(coords[1:],[.025,.975],axis=0).T.tolist(),
             cross_half_coordinate_r=corr,median_partition_mean_interaction_D_C=np.median(profiles[...,-2:].mean(axis=(1,2)),axis=0).tolist(),
             participants_are_only_resampling_units=True)
    assert np.isfinite(estimates).all()
    (DEST/"results.json").write_text(json.dumps(out,indent=2)+"\n")
    np.savez(DEST/"scores.npz",profiles=profiles,weights=weights,loss=loss)
    print(json.dumps(out,indent=2))

if __name__=="__main__":
    analyze()
