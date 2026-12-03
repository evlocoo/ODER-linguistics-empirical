"""Monte Carlo operating characteristics for a balanced single-probe role experiment."""
import csv
import json
import math
from pathlib import Path
import numpy as np
from scipy.stats import norm, t

ROOT = Path(__file__).resolve().parent
SEED = 20261201
REPS = 1200
DESIGNS = [(40,40,10), (80,40,10), (80,80,10), (80,80,20),
           (160,80,20), (160,80,40), (320,160,40), (640,320,40)]
EARLY = {"turnover": .7225, "acquisition": .6662305242915525, "null": .7036}
LATE = .7036
SCENARIOS = {"primary": (1,.94,.94), "low_slope": (.5,.94,.94),
             "high_slope": (2,.94,.94), "lower_completion": (1,.88,.88),
             "early_less_on_time": (1,.915,.94), "early_more_on_time": (1,.965,.94)}
METRICS = ["positive", "negative", "covers_truth", "excludes_rival", "closer_to_generator"]


def balanced_design(nread, nitem, q, rng):
    """Each reader/item appears equally often in each arm, with no re-exposed pairs."""
    assert nread % nitem == 0 and nitem % 2 == 0 and 2*q <= nitem
    rp = np.repeat(np.arange(nread//2),q)
    ip = (rp+np.tile(np.arange(q),nread//2)) % (nitem//2)
    swap = rng.integers(2,size=len(rp))
    reader = np.repeat(2*rp,4) + np.tile([0,0,1,1],len(rp))
    item = np.repeat(2*ip,4) + np.tile([0,1,0,1],len(ip))
    early = np.tile([True,False,False,True],len(rp)) ^ np.repeat(swap.astype(bool),4)
    assert len(np.unique(reader*nitem+item)) == len(early)
    for indices in [reader,item]:
        np.testing.assert_array_equal(np.bincount(indices[early]),np.bincount(indices[~early]))
        assert np.ptp(np.bincount(indices)) == 0
    return reader,item,early


def summarize_trials(outcome,reader,item,early,critical):
    """Two-way cluster HC0 with finite-group corrections and one trial per cell."""
    n_arm = len(early)//2
    means = (outcome[early].mean(),outcome[~early].mean())
    estimate = means[0]-means[1]
    residual = np.where(early,outcome-means[0],means[1]-outcome)
    aggregates = [np.bincount(keys,weights=residual) for keys in (reader,item)]
    def finite_ss(v):
        return len(v)/(len(v)-1)*np.dot(v,v)
    variance = (finite_ss(aggregates[0])+finite_ss(aggregates[1])-finite_ss(residual))/n_arm**2
    se = math.sqrt(variance) if variance > 0 else np.nan
    return estimate,se,critical*se


def simulate(design,scenario,model,rng,layout):
    nread,nitem,q = design
    reader,item,early = layout
    sign = np.where(early,1.,-1.)
    scale,comp_e,comp_l = SCENARIOS[scenario]
    p_e,p_l = EARLY[model]/.94,LATE/.94
    assert min(p_e,p_l)-(.04+.025+.5*scale*(.08+.06)) >= 0
    assert max(p_e,p_l)+(.04+.025+.5*scale*(.08+.06)) <= 1
    late_base = np.where(early,p_e,p_l)
    comp = np.where(early,comp_e,comp_l)
    truth = p_e*comp_e - p_l*comp_l
    reference = EARLY[model]-LATE
    if model!="null":
        other = "acquisition" if model=="turnover" else "turnover"
        rival = EARLY[other]-LATE
    crit=t.ppf(.975,min(nread,nitem)-1)
    records = np.zeros((REPS,3))
    def draw(count):
        return 2*rng.integers(0,2,size=count)-1
    for rep in range(REPS):
        reader_int, reader_slope=draw(nread)*.04,draw(nread)*(.08*scale)
        item_int, item_slope=draw(nitem)*.025,draw(nitem)*(.06*scale)
        choice = late_base+reader_int[reader]+item_int[item]+.5*sign*(reader_slope[reader]+item_slope[item])
        # Independent completion and choice yield one Bernoulli with this product.
        y = rng.random(len(early)) < comp*choice
        records[rep] = summarize_trials(y,reader,item,early,crit)
    est,se,hw=records.T
    ok=np.isfinite(hw)
    lower,upper=est-hw,est+hw
    # All interval proportions condition on a defined interval; the count is reported.
    events = {"positive":lower>0,"negative":upper<0,"covers_truth":(lower<=truth)&(truth<=upper)}
    if model!="null":
        events["excludes_rival"] = lower>rival if reference>rival else upper<rival
        events["closer_to_generator"] = np.abs(est-reference)<np.abs(est-rival)
    entry=dict(readers=nread,items=nitem,trials_per_reader_arm=q,trials_total=len(early),
               scenario=scenario,model=model,n_rep=REPS,n_undefined=int((~ok).sum()),
               expected_contrast=truth,witness_contrast=reference,mean_estimate=est.mean(),
               empirical_sd=est.std(ddof=1),mcse_mean=est.std(ddof=1)/np.sqrt(REPS),
               mean_cluster_se=np.mean(se[ok]),mean_halfwidth95=np.mean(hw[ok]))
    for name in METRICS:
        if name not in events:
            for k in [name,name+"_lo",name+"_hi"]: entry[k]=None
            continue
        use=events[name] if name=="closer_to_generator" else events[name][ok]
        p=use.mean(); n=len(use);z=norm.ppf(.975)
        center=(p+z*z/(2*n))/(1+z*z/n)
        spread=z*np.sqrt(p*(1-p)/n+z*z/(4*n*n))/(1+z*z/n)
        entry.update({name:p,name+"_lo":max(0,center-spread),name+"_hi":min(1,center+spread)})
    return entry


def main():
    out=[]
    for j,design in enumerate(DESIGNS):
        layout=balanced_design(*design,np.random.default_rng([SEED,90,j]))
        for s,(scenario,_) in enumerate(SCENARIOS.items()):
            if scenario!="primary" and design not in [(160,80,20),(640,320,40)]: continue
            for m,model in enumerate(EARLY):
                rng=np.random.default_rng([SEED,j,s,m])
                out.append(simulate(design,scenario,model,rng,layout))
        print('finished',design,flush=True)
    with (ROOT/'operating_characteristics.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=out[0].keys());writer.writeheader();writer.writerows(out)
    (ROOT/'run_metadata.json').write_text(json.dumps(dict(seed=SEED,reps_per_cell=REPS,
        simulated_datasets=REPS*len(out),designs=DESIGNS,scenarios=SCENARIOS,
        early_correct_on_time=EARLY,delayed_correct_on_time=LATE,
        compliance_reference=.94,numpy=np.__version__),indent=2)+'\n')


if __name__=='__main__':
    main()
