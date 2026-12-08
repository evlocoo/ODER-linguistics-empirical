"""Compare independently reconstructed behavioral targets with the two analysis pipelines."""
import argparse
import importlib.util
import json
from pathlib import Path

import numpy as np
from verify_targets import load_ucl, pair_indices, profile, run


def largest_difference(a,b):
    err=float(np.max(np.abs(a-b)))
    np.testing.assert_allclose(a,b,rtol=0,atol=1e-11)
    return err


def reduced_checks(archive, cube):
    readers, rt, splits, _=load_ucl(archive)
    lengths=rt.groupby('sent_nr').word_pos.nunique()
    assert lengths.sum()==4957
    errors=[]
    for i in (0,26,53):
        rows=rt[rt.subj_nr==readers[i]].sort_values(["sent_nr","word_pos"]).reset_index(drop=True)
        ids=rows.sent_nr.to_numpy()
        x,y=rows.surprisal.to_numpy(),rows.log_rt.to_numpy()
        pairs=[pair_indices(rows,k,"retained") for k in range(3)]
        for split in (0,7,15):
            by_side=splits.iloc[:,split].loc[np.unique(ids)]
            for side in [0,1]:
                available=by_side.index[by_side==side].to_numpy()
                ordered=np.array(sorted(available,key=lambda j:(lengths.loc[j],j)))
                for schedule in (0,7):
                    previous=set()
                    for level,per_stratum in enumerate((1,2,3,4)):
                        selected=[]
                        for s,group in enumerate(np.array_split(ordered,12)):
                            rng=np.random.default_rng([20261201,int(readers[i]),split+1,side,s])
                            ordered_group=rng.permutation(group)
                            first=schedule*len(group)//8
                            for j in range(per_stratum):
                                selected.append(ordered_group[(first+j)%len(group)])
                        assert len(set(selected))==12*per_stratum and previous.issubset(selected)
                        previous=set(selected)
                        values=profile(x,y,np.isin(ids,selected),pairs)
                        errors.append(largest_difference(cube[level,split,side,schedule,i],values))
    return len(errors),max(errors)


def incremental_effects(target,generated,pace):
    # Explicit integer duplication keeps all copies of the test reader out of training.
    n=target.shape[2]
    draws=[np.ones(n,dtype=int),np.random.default_rng(20261121).multinomial(n,[1/n]*n)]
    estimates=[]
    for multiplicity in draws:
        losses=np.zeros((16,2,2))
        for part in range(16):
            for src in (0,1):
                dest=1-src
                y=target[part,dest]
                base=np.column_stack((generated[part,dest],pace[part,src]))
                for seed in range(130,135):
                    fold=np.argsort(np.random.default_rng(seed).random(n))%5
                    for hold in range(5):
                        tr=np.repeat(np.flatnonzero(fold!=hold),multiplicity[fold!=hold])
                        te=np.repeat(np.flatnonzero(fold==hold),multiplicity[fold==hold])
                        for k,z in enumerate((base,np.column_stack((base,target[part,src])))):
                            x=np.column_stack((np.ones(n),z))
                            coeff=np.linalg.lstsq(x[tr],y[tr],rcond=None)[0]
                            err=(y[te]-x[te]@coeff)/y[tr].std(axis=0)
                            losses[part,k]+=(err**2).sum(axis=0)
        joint=100*np.median(1-losses[:,1].sum(axis=-1)/losses[:,0].sum(axis=-1))
        separate=100*np.median(1-losses[:,1]/losses[:,0],axis=0)
        estimates.append([joint,*separate])
    return np.array(estimates)


def full_depth_effects(cube,common_target):
    # Literal held-out row predictions. Standardize within training fold, solve
    # full OLS and find rank-one fitted direction from its singular vectors.
    gains=[]
    for i,x in enumerate(cube):
        schedules=1 if i==len(cube)-1 else x.shape[2]
        loss=np.zeros((16,2))
        for part in range(16):
            for src in (0,1):
                y=common_target[part,1-src]
                for k in range(schedules):
                    a=x[part,src,k]
                    for seed in range(130,135):
                        f=np.argsort(np.random.default_rng(seed).random(len(y)))%5
                        for hold in range(5):
                            train=f!=hold
                            xstd=(a-a[train].mean(axis=0))/a[train].std(axis=0)
                            ystd=(y-y[train].mean(axis=0))/y[train].std(axis=0)
                            beta=np.linalg.lstsq(xstd[train],ystd[train],rcond=None)[0]
                            u=np.linalg.svd(xstd[train]@beta,full_matrices=False)[2][0]
                            yh=xstd[~train]@beta
                            for j,pred in enumerate((yh,np.outer(yh@u,u))):
                                loss[part,j]+=np.sum((ystd[~train]-pred)**2)
        gains.append(100*np.median(1-loss[:,0]/loss[:,1]))
    return gains


def verify(archive,immediate_file,depth_dir,cache=None):
    if cache is None:
        readers,observed,direct,reference=run(archive)
    else:
        with np.load(cache) as a:
            readers=a["readers"]
            observed={m:a[m] for m in ("exact","retained")}
            direct={m:a[m] for m in ("linear","spline")}
        reference={}
    immediate={"expected_coordinates_per_surface":int(observed["exact"].size)}
    with np.load(immediate_file) as design:
        np.testing.assert_array_equal(readers,design["readers"])
        immediate["observed"]=largest_difference(observed["exact"],design["observed"])
        for label in ("linear","spline"):
            key="generated_flexible" if label=="spline" else "generated_linear"
            immediate[label]=largest_difference(direct[label],design[key][:,::-1])
        raw_readers,rt,splits,_=load_ucl(archive)
        np.testing.assert_array_equal(raw_readers,readers)
        pace=np.empty((16,2,len(readers)))
        for i,(_,frame) in enumerate(rt.groupby("subj_nr",sort=True)):
            halves=splits.loc[frame.sent_nr].values
            for part in range(16):
                for side in (0,1):
                    pace[part,side,i]=frame.log_rt.to_numpy()[halves[:,part]==side].mean()
        immediate["pace"]=largest_difference(pace,design["mean_log_time"])
        for label in ("linear","spline"):
            score_name="flexible" if label=="spline" else "linear"
            result=incremental_effects(observed["exact"],direct[label],pace)
            with np.load(immediate_file.parent/f"scores_{score_name}.npz") as scores:
                j=list(scores["comparisons"]).index("augmented_vs_rival")
                discrepancy=float(np.max(np.abs(result-scores["percent_gains"][j,:2])))
                if discrepancy>1e-6:
                    raise ValueError(f"Independent held-out immediate gain disagrees by {discrepancy}")
            immediate[score_name+"_incremental_gain_point_and_bootstrap1_percentage"]=result.tolist()
            immediate[score_name+"_gain_max_difference_percentage_points"]=discrepancy
    spec=importlib.util.spec_from_file_location("depth_data_under_review",depth_dir/"data.py")
    engine=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(engine)
    cube,_=engine.construct(archive)
    # Same observed outcome across schedules for every participant and target half.
    ref=np.broadcast_to(observed["retained"][:,:,None],cube[-1].shape)
    complete=largest_difference(ref,cube[-1])
    n_reduced,e_reduced=reduced_checks(archive,cube)
    gains=full_depth_effects(cube,observed["retained"])
    with (depth_dir/"results.json").open() as f:
        published=json.load(f)
    original=[published["depths"][m]["full_vs_rank_one"]["estimate_pct"] for m in
              ("12","24","36","48","all")]
    err=largest_difference(np.array(gains),np.array(original))
    return dict(immediate_max_absolute_errors=immediate,
                depth=dict(max_full_target_error=complete,n_reduced_checks=n_reduced,
                          max_reduced_profile_error=e_reduced,gains_percentage=gains,
                          max_error_gain_percentage_points=err),
                max_error_canonical_half_correlations=reference)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--input",type=Path,required=True)
    p.add_argument("--immediate-design",type=Path,required=True)
    p.add_argument("--depth-dir",type=Path,default=Path(__file__).resolve().parent.parent/"depth")
    p.add_argument("--cache",type=Path,help="Optional independent verify_targets.py working arrays")
    args=p.parse_args()
    print(json.dumps(verify(args.input,args.immediate_design,args.depth_dir,args.cache),indent=2))
