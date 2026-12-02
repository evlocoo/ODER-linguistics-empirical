"""Execute the locked UCL reading-profile transfer. Set OPENBLAS_NUM_THREADS=1."""
import argparse
import csv
from pathlib import Path
import hashlib
import json
import numpy as np
import pandas as pd
from models import prediction_errors
from profiles import build_profiles
from rank_ci import rank_gain_ci

SPECS = [('retained','log'),('retained','raw'),('exact','log'),('adjusted','log')]
SEED = 20261121

def checksum(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def split_sentences(rt):
    counts = rt.groupby('sent_nr').agg(length=('word_pos','nunique'), coverage=('subj_nr','nunique')).reset_index()
    ordered = counts.sort_values(['length','coverage','sent_nr']).sent_nr.to_numpy()
    ids = np.sort(ordered)
    rows = []
    for seed in range(9100, 9116):
        rng = np.random.default_rng(seed)
        flips = rng.integers(2, size=len(ids)//2)
        ordered_side = np.column_stack([flips,1-flips]).ravel()
        if len(ids)%2:
            ordered_side = np.r_[ordered_side, rng.integers(2)]
        rows.append(ordered_side[np.argsort(ordered)])
    return ids, np.stack(rows)

def score(pr, with_ci):
    loss = prediction_errors(pr).sum(axis=1)
    part_gains = 1-loss[:,3,None]/loss[:,:3]
    labels = ['rank1','bend','endpoint']
    result = {name:dict(gain=float(np.median(g)), positive_partitions=int((g>0).sum())) for name,g in zip(labels,part_gains.T)}
    result['median_correlation'] = [float(np.median([np.corrcoef(p[0,:,i],p[1,:,i])[0,1] for p in pr])) for i in range(2)]
    if with_ci:
        fast = rank_gain_ci(pr)
        for name,key in [('rank1','rank_one'),('endpoint','endpoint')]:
            estimate = fast[key]
            np.testing.assert_allclose(estimate['point'],result[name]['gain'],atol=2e-9)
            result[name].update(ci95=estimate['ci95'].tolist(), invalid_draws=estimate['invalid_draw_count'])
        n=pr.shape[2]
        draws=[]
        for w in np.random.default_rng(SEED).multinomial(n,np.full(n,1/n),size=499):
            err = (prediction_errors(pr,w)*w[None,:,None]).sum(axis=1)
            draws.append(np.median(1-err[:,3,None]/err[:,:3],axis=0))
        draws=np.array(draws)
        np.testing.assert_allclose(draws[:,0],fast['rank_one']['draws'],atol=1e-8)
        np.testing.assert_allclose(draws[:,2],fast['endpoint']['draws'],atol=1e-8)
        result['bend'].update(ci95=np.quantile(draws[:,1],[.025,.975]).tolist(),invalid_draws=int((~np.isfinite(draws[:,1])).sum()))
    return result

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input',type=Path,help='Original UCL SPR and pinned predictors')
    parser.add_argument('output',type=Path)
    args=parser.parse_args()
    data,out=args.input,args.output
    out.mkdir(exist_ok=True,parents=True)
    rtpath=data/'selfpacedreading.RT.txt'
    assert checksum(rtpath)=='3e198836132653675a155bdce2e6f94873ede9f1771765458d127c48abb58ff9'
    rt=pd.read_csv(rtpath,sep='\t',usecols=['subj_nr','sent_nr','word_pos','word','RT'],quoting=csv.QUOTE_NONE,keep_default_na=False)
    rt['RT']=pd.to_numeric(rt.RT,errors='coerce')
    meta=pd.read_csv(data/'selfpacedreading.subj.txt',sep='\t')
    pred=pd.read_csv(data/'predictors.tsv',sep='\t',keep_default_na=False)
    ids,sides=split_sentences(rt)
    keys=['sent_nr','word_pos','word']
    unique=rt[keys].drop_duplicates()
    assert len(unique)==len(pred)==4957 and not unique.duplicated(keys[:2]).any()
    matched=rt.merge(pred[keys+['surprisal']],on=keys,how='left',validate='many_to_one')
    assert len(matched)==353584 and np.isfinite(matched.surprisal).all()
    foldtable=pd.DataFrame(sides.T,columns=[f'split_{i+1}' for i in range(len(sides))])
    foldtable.insert(0,'sent_nr',ids)
    foldtable.to_csv(out/'sentence_splits.csv',index=False,lineterminator='\n')
    result=dict(sentence_count=len(ids),n_token_positions=len(unique),original_rows=len(rt),original_readers=rt.subj_nr.nunique(),predictor_sha256=checksum(data/'predictors.tsv'),specifications={})
    for pop in ['primary_native','all_languages']:
        eligible=meta.correct.ge(.8)
        if pop=='primary_native':
            eligible &= meta.age_en.eq(0)
        readers=np.sort(meta.loc[eligible,'subj_nr'])
        specs=SPECS if pop=='primary_native' else SPECS[:1]
        all_profiles=[]
        keep=np.ones(len(readers),bool)
        for mode,transform in specs:
            profiles,counts=build_profiles(matched,sides,ids,readers,mode=mode,transform=transform,stimuli=unique)
            keep &= np.isfinite(profiles).all(axis=(0,1,3)) & (counts[...,2]>=100).all(axis=(0,1))
            all_profiles.append((profiles,counts))
        for (mode,transform),(p,c) in zip(specs,all_profiles):
            name=f'{pop}_{mode}_{transform}'
            pr=p[:,:,keep,:]
            info=score(pr,name=='primary_native_retained_log')
            eligible_rows=matched.subj_nr.isin(readers[keep])
            include=eligible_rows & matched.RT.gt(100)&matched.RT.lt(3000)
            info.update(n_metadata=len(readers), n_analyzed=int(keep.sum()), excluded_ids=readers[~keep].tolist(),
                        input_rows=int(eligible_rows.sum()), retained_rows=int(include.sum()),
                        min_lag2_pairs_per_half=int(c[:,:,keep,2].min()))
            result['specifications'][name]=info
            print(name, json.dumps(info),flush=True)
    (out/'results.json').write_text(json.dumps(result,indent=2)+'\n')

if __name__=='__main__':
    main()
