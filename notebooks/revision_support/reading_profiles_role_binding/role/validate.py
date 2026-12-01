"""Compare empirical variability to an independently calculated variance for this generator."""
import csv
import math
from pathlib import Path
from statistics import NormalDist

root=Path(__file__).resolve().parent

def wilson(hits,n):
    p=hits/n
    z=NormalDist().inv_cdf(.975)
    center=(p+z*z/(2*n))/(1+z*z/n)
    half=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/(1+z*z/n)
    return max(0,center-half),min(1,center+half)

def main():
    import json
    meta=json.loads((root/'run_metadata.json').read_text())
    audits=[]
    with (root/'operating_characteristics.csv').open() as f:
        for row in csv.DictReader(f):
            nread,nitem,q=[int(row[key]) for key in ('readers','items','trials_per_reader_arm')]
            scale,ce,cl=meta['scenarios'][row['scenario']]
            intercept=[.04,.025]; slope=[scale*.08,scale*.06]
            probability_variance=sum(x*x for x in intercept)+sum(x*x for x in slope)/4
            ce0=meta['early_correct_on_time'][row['model']]/.94
            cl0=meta['delayed_correct_on_time']/.94
            latent=((ce-cl)**2*intercept[0]**2+((ce+cl)/2)**2*slope[0]**2)/nread
            latent+=((ce-cl)**2*intercept[1]**2+((ce+cl)/2)**2*slope[1]**2)/nitem
            residual=sum(m*(1-m)-c*c*probability_variance for c,m in [(ce,ce*ce0),(cl,cl*cl0)])/(nread*q)
            analytic_sd=math.sqrt(latent+residual)
            n=int(row['n_rep'])-int(row['n_undefined'])
            rejection=sum(float(row[k]) for k in ['negative','positive'])
            k=round(n*rejection)
            lo,hi=wilson(k,n)
            audits.append(dict(readers=nread,items=nitem,q=q,scenario=row['scenario'],model=row['model'],
                 observed_D_truth=float(row['expected_contrast']),analytic_sd=analytic_sd,
                 empirical_sd_over_analytic=float(row['empirical_sd'])/analytic_sd,
                 mean_cluster_se_over_analytic=float(row['mean_cluster_se'])/analytic_sd,
                 rejection_either_direction=k/n,rejection_wilson_lo=lo,rejection_wilson_hi=hi))
    with (root/'variance_check.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=audits[0]);w.writeheader();w.writerows(audits)


if __name__=='__main__':
    main()
