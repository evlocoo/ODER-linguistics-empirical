import numpy as np
import pandas as pd
from profiles import build_profiles, CONTRASTS
rng=np.random.default_rng(410)
readers=[19,2]
sentences=[11,7,2,5]
assignment=np.array([[0,1,1,0],[0,0,1,1]])
words='one purple area pebbles a red cedar near purple green unearths his quick sky today'.split()
entries=[]
for j,sentence in enumerate(sentences):
    for i,reader in enumerate(readers):
        for k in range(1,14+j):
            word=words[(k+j)%len(words)]
            x=1+rng.random()*5
            rt=150+150*rng.random()+12*x
            if k==5: rt=3000
            if k==8 and j==0: rt=100
            if k==11 and j==1: x=np.nan
            entries.append((reader,sentence,k,word,rt,x))
d=pd.DataFrame(entries,columns=['subj_nr','sent_nr','word_pos','word','RT','surprisal'])
v=d[['sent_nr','word_pos','word']].drop_duplicates()
freq=v.word.str.casefold().value_counts().to_dict()
def direct(mode,tf):
    result=np.full((2,2,2,3),np.nan);counts=np.zeros_like(result)
    for p in range(2):
      for side in range(2):
       for ri,r in enumerate(readers):
        gs=[d[(d.subj_nr==r)&(d.sent_nr==sentences[j])].sort_values('word_pos') for j in np.flatnonzero(assignment[p]==side)]
        whole=[t.surprisal for g in gs for t in g.itertuples() if 100<t.RT<3000 and np.isfinite(t.surprisal)]
        for k in range(3):
         xx=[]; yy=[]; zz=[]
         for g in gs:
          maxpos=g.word_pos.max(); use=list(g[g.RT.between(100,3000,inclusive='neither')].itertuples())
          idx={t.word_pos:t for t in use}
          for i,a in enumerate(use):
           b=use[i+k] if mode=='retained' and i+k<len(use) else idx.get(a.word_pos+k) if mode!='retained' else None
           if b is None or not np.isfinite(a.surprisal):continue
           xx.append(a.surprisal);yy.append(np.log(b.RT) if tf=='log' else b.RT)
           zz.append([1,len(a.word),len(b.word),(a.word_pos-1)/(maxpos-1),(b.word_pos-1)/(maxpos-1),float(b.word_pos==maxpos),np.log(freq[a.word]),np.log(freq[b.word])])
         x,y,z=map(np.array,(xx,yy,zz));counts[p,side,ri,k]=len(x)
         if mode=='adjusted':
          x0=x-z@np.linalg.lstsq(z,x,rcond=None)[0];y0=y-z@np.linalg.lstsq(z,y,rcond=None)[0]
          result[p,side,ri,k]=x0@y0/(x0@x0)
         else:result[p,side,ri,k]=np.mean((x-x.mean())*(y-y.mean()))/np.var(whole)
    return result@CONTRASTS.T,counts
for mode,tf in [('exact','raw'),('exact','log'),('retained','log'),('retained','raw'),('adjusted','log')]:
 a,n=build_profiles(d,assignment,sentences,readers,mode=mode,transform=tf)
 b,m=direct(mode,tf);np.testing.assert_array_equal(n,m);np.testing.assert_allclose(a,b,atol=2e-8,rtol=2e-8)
 print(mode,tf,'counts',n[0,0,0], 'max slope contrast difference',np.abs(a-b).max())
# One reader, full slope denominator = var(1,2,4,5)=2.5. Lag 1 retained has
# focal [1,2,4], responses [220,240,250]; exact has focal [1,4], response [220,250].
g=pd.DataFrame({'subj_nr':1,'sent_nr':10,'word_pos':[1,2,3,4,5],'word':list('abcde'),'RT':[210,220,3000,240,250],'surprisal':[1.,2.,3.,4.,5.]})
r,c=build_profiles(g,[[0]],[10],[1],mode='retained',transform='raw',min_pairs=1)
e,f=build_profiles(g,[[0]],[10],[1],mode='exact',transform='raw',min_pairs=1)
np.testing.assert_array_equal(c[0,0,0],[4,3,2]);np.testing.assert_array_equal(f[0,0,0],[4,2,1])
np.testing.assert_allclose(r[0,0,0],np.array([10,(130/9)/2.5,1.0])@CONTRASTS.T)
np.testing.assert_allclose(e[0,0,0],np.array([10,9,0])@CONTRASTS.T)
print('hand result with excluded internal position:',r[0,0,0],e[0,0,0])
