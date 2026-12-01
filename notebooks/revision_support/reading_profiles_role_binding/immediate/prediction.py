"""Paired reader-held-out tests for generated and measured reading-time profiles."""
import numpy as np

MODEL_NAMES = ["training_mean","rival","augmented","generator_only_mapped","generator_unmapped","observed_and_pace"]
# Unified design column order: generated target D,C; calibration pace; observed calibration D,C; target D,C.
FEATURES = {
    "training_mean": [], "rival": [0,1,2], "augmented": [0,1,2,3,4],
    "generator_only_mapped": [0,1], "observed_and_pace": [2,3,4],
}
COMPARISONS = {
    "rival_vs_mean": ("rival","training_mean"),
    "augmented_vs_rival": ("augmented","rival"),
    "augmented_vs_mean": ("augmented","training_mean"),
    "generated_mapped_without_pace_vs_mean": ("generator_only_mapped","training_mean"),
    "generated_unmapped_vs_mean": ("generator_unmapped","training_mean"),
    "measured_profile_plus_pace_vs_mean": ("observed_and_pace","training_mean"),
}
SEED = 20261121

def median_gains(loss):
    """Both coordinates enter the joint outcome in training-standardized units."""
    joint = loss.sum(axis=-1,keepdims=True)
    scores = np.concatenate((joint,loss),axis=-1)
    out = {}
    for label,(model,base) in COMPARISONS.items():
        relative = 1-scores[...,MODEL_NAMES.index(model),:]/scores[...,MODEL_NAMES.index(base),:]
        out[label] = np.median(relative,axis=-2)
    return out

def record_moments(values):
    # Affine changes of units for the numerical moment calculation only.
    # Fixed across all readers, folds and draws; training moments below determine the scores.
    v = values.copy()
    v *= np.array([100,100,1,100,100,100,100])
    v[...,2] -= 6
    v = np.concatenate((np.ones_like(v[...,:1]),v),axis=-1)
    # p=partition x source half; r=reader; j,k=variables (includes intercept).
    gram = np.einsum("prj,prk->rpjk",v,v)
    return np.ascontiguousarray(gram.reshape(len(gram),-1))

def score_moment_block(train,test):
    mass = train[...,0,0]
    assert (mass>0).all()
    t_mass = test[...,0,0]
    m = train[...,0,1:]/mass[...,None]
    mm = m[...,None,:]*m[...,:,None]
    centered = train[...,1:,1:] - mass[...,None,None]*mm
    test_m = m[...,None,:]*test[...,1:,0,None]
    test_centered = test[...,1:,1:] - test_m - test_m.swapaxes(-1,-2) + t_mass[...,None,None]*mm
    sd = np.sqrt(centered.diagonal(axis1=-2,axis2=-1)/mass[...,None])
    assert np.isfinite(sd).all() and (sd>0).all()
    unit = sd[...,None,:]*sd[...,:,None]
    train_std = centered/unit
    test_std = test_centered/unit
    yy = test_std[...,5:7,5:7].diagonal(axis1=-2,axis2=-1)
    losses = np.empty((*mass.shape,len(MODEL_NAMES),2))
    for name,cols in FEATURES.items():
        if not cols:
            score = yy
        else:
            train_xx = train_std[...,cols,:][...,cols]
            train_xy = train_std[...,cols,5:7]
            # Same pseudoinverse convention throughout, including bootstrap rank deficiencies.
            beta = np.linalg.pinv(train_xx,hermitian=True,rcond=1e-12) @ train_xy
            test_xx = test_std[...,cols,:][...,cols]
            test_xy = test_std[...,cols,5:7]
            score = yy - 2*(beta*test_xy).sum(axis=-2) + (beta*(test_xx@beta)).sum(axis=-2)
        losses[...,MODEL_NAMES.index(name),:] = score
    # No calibration mapping: directly compare absolute generated coordinates to observed coordinates.
    for j in (0,1):
        ig,iy = j+1,j+6
        error = test[...,ig,ig]+test[...,iy,iy]-2*test[...,ig,iy]
        losses[...,MODEL_NAMES.index("generator_unmapped"),j] = error/sd[...,j+5]**2
    if not np.isfinite(losses).all() or losses.min() < -1e-7:
        raise ArithmeticError("Nonfinite or negative squared prediction error.")
    return np.maximum(losses,0)

def weighted_losses(values,folds,weights,chunk_size=50):
    # values: partition, direction, reader, variables. Each directional target is the opposite half.
    p,_,n,_ = values.shape
    bank = record_moments(values.reshape(2*p,n,-1))
    test_sets = [np.flatnonzero(a==f) for a in folds for f in range(5)]
    all_loss = []
    for start in range(0,len(weights),chunk_size):
        w = weights[start:start+chunk_size]
        total = (w@bank).reshape(len(w),2*p,8,8)
        loss = np.zeros((len(w),2*p,len(MODEL_NAMES),2))
        for idx in test_sets:
            test = (w[:,idx]@bank[idx]).reshape(len(w),2*p,8,8)
            loss += score_moment_block(total-test,test)
        all_loss.append(loss.reshape(len(w),p,2,len(MODEL_NAMES),2).sum(axis=2))
    return np.concatenate(all_loss)

def direct_check(values,folds,weights):
    """Independent reader-by-reader predictions with weighted centered least squares."""
    p = len(values)
    loss = np.zeros((p,len(MODEL_NAMES),2))
    for part in range(p):
        for v in values[part]:
            for assignments in folds:
                for f in range(5):
                    it = assignments==f
                    tr = ~it & (weights>0)
                    w = weights[tr]
                    mean = np.average(v[tr],axis=0,weights=w)
                    sd = np.sqrt(np.average((v[tr]-mean)**2,axis=0,weights=w))
                    z = (v-mean)/sd
                    y = z[:,5:]
                    for name,cols in FEATURES.items():
                        if cols:
                            x = z[:,cols]
                            b = np.linalg.lstsq(x[tr]*np.sqrt(w[:,None]),y[tr]*np.sqrt(w[:,None]),rcond=1e-12)[0]
                            pred = x[it]@b
                        else:
                            pred = np.zeros_like(y[it])
                        loss[part,MODEL_NAMES.index(name)] += (weights[it,None]*(y[it]-pred)**2).sum(axis=0)
                    raw_err = (v[it,:2]-v[it,5:])/sd[5:]
                    loss[part,MODEL_NAMES.index("generator_unmapped")] += (weights[it,None]*raw_err**2).sum(axis=0)
    return loss

def evaluate(work):
    design=np.load(work/"design.npz")
    obs,pace,folds=(design[k] for k in ("observed","mean_log_time","reader_folds"))
    n=obs.shape[2]
    rng=np.random.default_rng(SEED)
    weights=np.vstack((np.ones(n),rng.multinomial(n,np.full(n,1/n),size=499)))
    results={}
    for which in ("flexible","linear"):
        values=np.concatenate((design["generated_"+which],pace[...,None],obs,obs[:,::-1]),axis=-1)
        losses=weighted_losses(values,folds,weights)
        # Exercise both zero-weight readers and weighted refitting in the independent check.
        for k in (0,1):
            idx=[0,7,15]
            np.testing.assert_allclose(losses[k,idx],direct_check(values[idx],folds,weights[k]),rtol=4e-9,atol=2e-7)
        summary={}
        for label,g in median_gains(losses).items():
            assert np.isfinite(g).all()
            summary[label]={}
            for j,axis in enumerate(("joint","D","C")):
                vals=100*g[:,j]
                summary[label][axis]=dict(gain_percent=float(vals[0]),ci95_percent=np.quantile(vals[1:],[.025,.975]).tolist(),
                                          invalid_bootstrap_draws=0)
        summary["median_partition_error_per_reader_direction_and_repeat"]={name:np.median(losses[0,:,i]/(n*2*len(folds)),axis=0).tolist() for i,name in enumerate(MODEL_NAMES)}
        names=list(COMPARISONS)
        np.savez_compressed(work/("scores_"+which+".npz"),weighted_losses=losses,weights=weights,models=MODEL_NAMES,
                            comparisons=names,percent_gains=np.stack([median_gains(losses)[k] for k in names])*100)
        results[which]=summary
    return results
