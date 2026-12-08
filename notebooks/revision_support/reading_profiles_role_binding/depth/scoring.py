"""Reader-held-out prediction using weighted sufficient moments and direct validation."""
import numpy as np


def folds(n):
    return [np.argsort(np.random.default_rng(seed).random(n))%5 for seed in range(130,135)]


def moment_bank(x,y):
    a,b=x.transpose(2,0,1)
    c,d=y.transpose(2,0,1)
    vals=[a,b,c,d,a*a,b*b,a*b,c*c,d*d,a*c,a*d,b*c,b*d]
    return np.ascontiguousarray(np.stack(vals,axis=-1).transpose(1,0,2)).reshape(x.shape[1],-1)


def score_moments(train,test,nt,ne):
    # Weighted sums have axes (bootstrap draw, measurement layout, raw moment).
    tr=np.moveaxis(train,-1,0)
    te=np.moveaxis(test,-1,0)
    m=tr[:4]/nt
    # Order mirrors the quadratic products in moment_bank.
    left=np.array([0,1,0,2,3,0,0,1,1])
    right=np.array([0,1,1,2,3,2,3,2,3])
    prod=m[left]*m[right]
    cov=tr[4:]/nt-prod
    scatter=te[4:]-m[left]*te[right]-m[right]*te[left]+ne*prod
    va,vb,ab,vc,vd,ac,ad,bc,bd=cov
    if np.any(np.minimum(np.minimum(va,vb),np.minimum(vc,vd))<=0):
        raise ValueError("Undefined training coordinate")
    scale=np.sqrt(cov[[0,1,3,4]])
    base = scale[left]*scale[right]
    s=scatter/base
    xx=ab/base[2]
    xy=cov[5:]/base[5:]
    det=1-xx**2
    if np.any(det<=1e-12): raise ValueError("Degenerate design in bootstrap fit")
    a,b=(xy[0]-xx*xy[2])/det,(xy[1]-xx*xy[3])/det
    c,d=(xy[2]-xx*xy[0])/det,(xy[3]-xx*xy[1])/det
    # Principal axis of the 2×2 scatter of training-fitted, standardized responses.
    aa=xy[0]*a+xy[2]*c
    dd=xy[1]*b+xy[3]*d
    ad=xy[0]*b+xy[2]*d
    theta=.5*np.arctan2(2*ad,aa-dd)
    u,v=np.cos(theta),np.sin(theta)
    ab1,cd1=a*u+b*v,c*u+d*v
    baseline=s[3]+s[4]

    def loss(a,b,c,d):
        linear = a*s[5]+b*s[6]+c*s[7]+d*s[8]
        quad = s[0]*(a*a+b*b)+s[1]*(c*c+d*d)+2*s[2]*(a*c+b*d)
        return baseline-2*linear+quad
    return np.stack([loss(a,b,c,d),loss(ab1*u,ab1*v,cd1*u,cd1*v),baseline],axis=-1)


def cross_validated_losses(x,y,weights,shape):
    # layout factors: partition, direction, schedule. Arrays: layout, reader, coordinate.
    n=x.shape[1]
    bank=moment_bank(x,y)
    assignments=folds(n)
    held=[np.flatnonzero(f==k) for f in assignments for k in range(5)]
    held_banks=[bank[ids] for ids in held]
    result=[]
    for i in range(0,len(weights),12):
        w=weights[i:i+12]
        total=w@bank
        all_loss=np.zeros((len(w),len(x),3))
        for ids,hbank in zip(held,held_banks):
            test_w=w[:,ids]
            te=test_w@hbank
            ne=test_w.sum(1)[:,None]
            nt=w.sum(1)[:,None]-ne
            tr=(total-te).reshape(len(w),len(x),13)
            te=te.reshape(tr.shape)
            all_loss+=score_moments(tr,te,nt,ne)
        # Sum the eight schedules and both directions before calculating partition gains.
        result.append(all_loss.reshape(len(w),*shape,3).sum((2,3)))
    return np.concatenate(result)


def direct_loss(x,y,w):
    """Reference estimator from literal fold predictions, separate linear algebra."""
    loss=np.zeros(3)
    for f in folds(len(w)):
        for k in range(5):
            tr=f!=k
            te=~tr
            def normalize(z):
                mean=np.average(z[tr],weights=w[tr],axis=0)
                sd=np.sqrt(np.average((z[tr]-mean)**2,weights=w[tr],axis=0))
                return (z-mean)/sd
            a,b=normalize(x),normalize(y)
            aw=a[tr]*np.sqrt(w[tr,None]); bw=b[tr]*np.sqrt(w[tr,None])
            full=np.linalg.lstsq(aw,bw,rcond=None)[0]
            axis=np.linalg.svd(aw@full,full_matrices=False)[2][0]
            rank=full@np.outer(axis,axis)
            for m,coef in enumerate((full,rank,np.zeros((2,2)))):
                loss[m]+=np.sum(w[te,None]*(b[te]-a[te]@coef)**2)
    return loss
