"""Follow-up precision estimates for all four previously locked sensitivity analyses."""
from pathlib import Path
import argparse, csv, json
import numpy as np
import pandas as pd
from run import split_sentences
from profiles import build_profiles
from rank_ci import rank_gain_ci

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('inputs',type=Path);ap.add_argument('output',type=Path)
    a=ap.parse_args()
    rt=pd.read_csv(a.inputs/'selfpacedreading.RT.txt',sep='\t',usecols=['subj_nr','sent_nr','word_pos','word','RT'],quoting=csv.QUOTE_NONE,keep_default_na=False)
    rt['RT']=pd.to_numeric(rt.RT,errors='coerce')
    keys=['sent_nr','word_pos','word']
    tok=pd.read_csv(a.inputs/'predictors.tsv',sep='\t',keep_default_na=False)
    rt=rt.merge(tok[keys+['surprisal']],on=keys,validate='many_to_one')
    meta=pd.read_csv(a.inputs/'selfpacedreading.subj.txt',sep='\t')
    sent,part=split_sentences(rt)
    source=json.loads((a.output/'results.json').read_text())['specifications']
    report={}
    for native,mode,trans in [(True,'exact','log'),(True,'adjusted','log'),(True,'retained','raw'),(False,'retained','log')]:
        name=('primary_native' if native else 'all_languages')+'_'+mode+'_'+trans
        readers=np.sort(meta.loc[meta.correct.ge(.8)&(meta.age_en.eq(0) if native else True),'subj_nr'])
        pr,c=build_profiles(rt,part,sent,readers,mode=mode,transform=trans,stimuli=tok)
        keep=(c[...,2]>=100).all(axis=(0,1)) & np.isfinite(pr).all(axis=(0,1,3))
        fit=rank_gain_ci(pr[:,:,keep,:]);report[name]={}
        for k,label in [('rank1','rank_one'),('endpoint','endpoint')]:
            stat=fit[label];np.testing.assert_allclose(stat['point'],source[name][k]['gain'],atol=1e-8)
            report[name][k]=stat['ci95'].tolist()
    (a.output/'diagnostic_intervals.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))
if __name__=='__main__': main()
