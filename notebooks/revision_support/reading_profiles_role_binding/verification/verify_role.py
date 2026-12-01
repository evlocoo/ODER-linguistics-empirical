"""Independent analytic sampling variance and Monte Carlo null for balanced role trials."""
import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import binomtest, t

PRIMARY = {"null":.7036, "turnover":.7225, "acquisition":.6662305242915525}
SCENARIOS = {"primary":(1,.94,.94),"low_slope":(.5,.94,.94),"high_slope":(2,.94,.94),
             "lower_completion":(1,.88,.88),"early_less_on_time":(1,.915,.94),
             "early_more_on_time":(1,.965,.94)}


def exact_moments(R,I,q,model,scenario):
    # D is the raw difference of balanced arm sample means, containing independent
    # population reader/item effects + conditionally independent outcome noise.
    scale,ce,cl=SCENARIOS[scenario]
    e,l=ce*PRIMARY[model]/.94,cl*.7036/.94
    ri,ii=.04,.025
    rs,is_=.08*scale,.06*scale
    shared=(ce-cl)**2*(ri**2/R+ii**2/I) + ((ce+cl)/2)**2*(rs**2/R+is_**2/I)
    departure_variance=ri**2+ii**2+(rs**2+is_**2)/4
    residual=(e*(1-e)+l*(1-l)-(ce**2+cl**2)*departure_variance)/(R*q)
    return e-l,np.sqrt(shared+residual)


def independent_null(nrep=3000):
    # Distinct implementation, random layout and seed. R x I contrast matrix,
    # entries 0 for missing cells and ±1 for early/late, no duplicated presentations.
    R,I,q = 160,80,20
    rng=np.random.default_rng(17122026)
    layout=np.zeros((R,I),np.int8)
    for k in range(R//2):
        for j in (k+np.arange(q))%(I//2):
            sign = rng.choice([-1,1])
            layout[2*k:2*k+2,2*j:2*j+2]=[[sign,-sign],[-sign,sign]]
    assert np.all(layout.sum(axis=0)==0) and np.all(layout.sum(axis=1)==0)
    assert np.all((layout!=0).sum(axis=1)==2*q)
    assert np.all((layout!=0).sum(axis=0)==2*q*R/I)
    estimates=[]; rejected=0; undefined=0
    crit=t.ppf(.975,min(R,I)-1)
    for i in range(nrep):
        def effects(n,dispersion):
            return rng.choice([-dispersion,dispersion],n)
        intercept=effects(R,.04)[:,None] + effects(I,.025)[None,:]
        slope=effects(R,.08)[:,None] + effects(I,.06)[None,:]
        pc=.7036/.94+intercept+layout*slope/2
        # Draw actual completion and choice independently (no product-probability shortcut).
        y=(rng.random((R,I))<pc)&(rng.random((R,I))<.94)
        a,b=y[layout>0].mean(),y[layout<0].mean()
        means=np.where(layout>0,a,b)
        score=layout*(y-means)/(R*q)
        v=(R/(R-1)*(score.sum(axis=1)**2).sum()
            +I/(I-1)*(score.sum(axis=0)**2).sum()
            -2*R*q/(2*R*q-1)*(score**2).sum())
        estimates.append(a-b)
        if v<=0:
            undefined+=1
        else:
            rejected+=abs(a-b)>crit*np.sqrt(v)
    n=nrep-undefined
    lo,hi=binomtest(rejected,n).proportion_ci(method="wilson")
    return dict(design=[R,I,q],reps=nrep,undefined=undefined,
                analytic_sd=exact_moments(R,I,q,"null","primary")[1],
                simulated_mean=np.mean(estimates),simulated_sd=np.std(estimates,ddof=1),
                rejection=rejected/n,rejection_wilson95=[lo,hi])


def run(table):
    result={"independent_null":independent_null()}
    rows=pd.read_csv(table,keep_default_na=False)
    means,sds=np.array([exact_moments(int(row.readers),int(row["items"]),
                            int(row.trials_per_reader_arm),row.model,row.scenario)
                         for _,row in rows.iterrows()]).T
    np.testing.assert_allclose(means,rows.expected_contrast,atol=1e-14,rtol=0)
    agreement=rows.empirical_sd/sds
    result.update(simulation_cells=len(rows),
                  empirical_over_exact_sd_range=[float(agreement.min()),float(agreement.max())],
                  max_abs_mcse_standardized_mean_deviation=float(np.max(abs(rows.mean_estimate-means)/(sds/np.sqrt(rows.n_rep)))),
                  max_abs_discrepancy_reported_generator_mean=float(max(abs(means-rows.expected_contrast))))
    return result


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("role_results_csv",type=Path)
    args=p.parse_args()
    print(json.dumps(run(args.role_results_csv),indent=2))
