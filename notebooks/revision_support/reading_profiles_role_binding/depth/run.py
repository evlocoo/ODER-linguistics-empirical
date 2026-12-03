"""Run the prespecified UCL depth comparison from a verified shared input ZIP."""
import argparse
import json
import os
from pathlib import Path

for name in ("OPENBLAS_NUM_THREADS","MKL_NUM_THREADS","OMP_NUM_THREADS"):
    os.environ[name]="1"
import numpy as np
from data import construct, DEPTHS
from scoring import cross_validated_losses,direct_loss


def summarize(draws):
    low,high=np.quantile(draws[1:],[.025,.975])
    return dict(estimate_pct=100*float(draws[0]),ci95_pct=[100*float(low),100*float(high)])


def run(archive):
    pr,n=construct(archive)
    rng=np.random.default_rng(20261121)
    weights=np.vstack([np.ones(54),rng.multinomial(54,np.ones(54)/54,size=499)])
    all_loss=[]; checks=[]
    for i,depth in enumerate(DEPTHS):
        # Full profiles are identical over schedules; multiplying restores equal loss weights.
        r=1 if depth=="all" else 8
        layout=(16,2,r)
        x=pr[i,:,:,:r].reshape(-1,54,2)
        y=pr[-1,:,::-1,:r].reshape(-1,54,2)
        idx=7 if depth!="all" else 0
        direct=np.array([direct_loss(x[idx],y[idx],w) for w in weights[:2]])
        fast=cross_validated_losses(x[idx:idx+1],y[idx:idx+1],weights[:2],(1,1,1))[:,0]
        np.testing.assert_allclose(direct,fast,atol=1e-8,rtol=1e-10)
        checks.append(float(np.max(np.abs(direct-fast))))
        ls=cross_validated_losses(x,y,weights,layout)*(8/r)
        if np.any(ls<=0) or not np.isfinite(ls).all(): raise ValueError("Nonpositive or invalid loss")
        all_loss.append(ls)
        print(f"Scored {depth} sentences",flush=True)
    loss=np.stack(all_loss)  # depth, (point and bootstrap), partition, model
    full,rank,mean=np.moveaxis(loss,-1,0)
    # Common outcome and common scale: training-mean loss is invariant across depths.
    np.testing.assert_allclose(mean,np.broadcast_to(mean[-1],mean.shape),atol=2e-7,rtol=1e-10)
    gains=np.median(1-full/rank,axis=-1)
    absolute=np.median(1-full/mean,axis=-1)
    rank_absolute=np.median(1-rank/mean,axis=-1)
    excess=np.median(full/full[-1]-1,axis=-1)
    np.testing.assert_allclose(gains[-1,0],.183195308,atol=1e-8)
    np.testing.assert_allclose(np.quantile(gains[-1,1:],[.025,.975]),[.0890,.3367],atol=.00005)
    summary={}
    for i,depth in enumerate(DEPTHS):
        summary[str(depth)]=dict(
            full_vs_rank_one=summarize(gains[i]),full_vs_training_mean=summarize(absolute[i]),
            rank_one_vs_training_mean=summarize(rank_absolute[i]),
            full_model_excess_loss_relative_to_all=summarize(excess[i]),
            workload_quantiles={name:np.quantile(n[i,...,j],[0,.25,.5,.75,1]).tolist()
                for j,name in enumerate(("observed_sentences","retained_words","lag_two_pairs"))},
            positive_partitions=int(np.sum(full[i,0]<rank[i,0])))
    gain_change=summarize(gains[3]-gains[0])
    # Difference of gains on a shared loss denominator is in percentage points.
    change=dict(estimate_pp=gain_change["estimate_pct"], ci95_pp=gain_change["ci95_pct"])
    return dict(readers=54,partitions=16,calibration_schedules=8,bootstrap_draws=499,
        invalid_draws=0,depths=summary,gain_difference_48_minus_12=change,
        checks=dict(full_anchor_reproduced=True, fixed_target_mean_loss_across_depths=True,
            maximum_direct_reference_loss_difference=max(checks)))

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inputs",required=True,type=Path)
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    result=run(args.inputs)
    args.output.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
