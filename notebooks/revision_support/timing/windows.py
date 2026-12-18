"""Reader-paired correlations and successive-response diagnostic (Appendix J.3)."""
import sys
import numpy as np
import pandas as pd
from middle import ROOT, SUPPORT
sys.path.insert(0,str(SUPPORT/'operator_checks'))
from checks import corpus_table, published_profiles


def interval(x, weights):
    # x: partition, half, reader. Both halves share the eligibility mask.
    valid = np.isfinite(x).all(1)
    a,b = np.where(valid[:,None,:],x,0).transpose(1,0,2)
    n,sa,sb,aa,bb,ab = [np.asarray(arr,float) @ weights.T for arr in (valid,a,b,a*a,b*b,a*b)]
    r = (n*ab-sa*sb)/np.sqrt((n*aa-sa**2)*(n*bb-sb**2))
    median = np.median(r,axis=0)
    return [median[0], *np.percentile(median[1:],[2.5,97.5])]


def complete(df, readers, texts):
    df = df.sort_values(['reader','text','pos'])
    assert not df.duplicated(['reader','text','pos']).any()
    r = pd.Index(readers).get_indexer(df.reader)
    s = pd.Index(texts).get_indexer(df.text)
    assert min(r.min(),s.min())>=0
    group = r*len(texts)+s
    pos = df.pos.to_numpy()
    start = np.flatnonzero((group[4:]==group[:-4]) & (pos[4:]-pos[:-4]==4))
    idx = start[:,None]+np.arange(5)
    assert (np.diff(pos[idx])==1).all() and (group[idx]==group[start,None]).all()
    idx = idx[np.isfinite(df.surprisal.to_numpy()[idx]).all(1)]
    surprisal, length, time = (df[k].to_numpy(float)[idx] for k in ['surprisal','length','RT'])
    # Order covariates so the last predictor is always focal surprisal.
    x = np.column_stack([np.ones(len(idx)),length,surprisal[:,[0,1,3,4,2]]])
    outcomes = []
    for y in (np.log(time), time):
        after, before = y[:,4]-y[:,3],y[:,0]-y[:,1]
        outcomes.extend([y[:,2],after,before,after-before])
    return group[idx[:,2]], np.column_stack([x,*outcomes])


def story_products(rows):
    """Residual products before pooling. Short stories can have zero residual variance."""
    nuisance = rows[:, :10]  # intercept, five lengths, four surrounding surprisals
    full = rows[:, :11]      # add focal surprisal
    responses = rows[:, [11, 12, 15, 16]]  # focal and downstream, log then raw
    def residuals(design, values):
        coef = np.linalg.lstsq(design, values, rcond=None)[0]
        return values - design @ coef

    partial = residuals(nuisance, np.column_stack((rows[:, 10], responses)))
    adjusted = residuals(full, responses)
    x = partial[:, 0]
    products = []
    for k in (0, 2):
        y, d = partial[:, 1+k:3+k].T
        a, b = adjusted[:, k:k+2].T
        products.append([x @ x, x @ y, x @ d, a @ a, a @ b])
    return np.array(products)


def check_sparse_stories():
    """Constant focal predictor and duplicate columns must leave finite products."""
    with np.errstate(all='raise'):
        for n in (4, 5):
            rows = np.ones((n, 19))
            t = np.arange(n, dtype=float)
            rows[:, [11,12,15,16]] = np.column_stack((t, 2*t, 3*t, -t))
            ss = (t-t.mean()) @ (t-t.mean())
            np.testing.assert_allclose(story_products(rows),
                [[0,0,0,ss,2*ss], [0,0,0,9*ss,-3*ss]], atol=1e-12, rtol=0)


def carry(stats, pool, eligible):
    xx,xy,xd,yy,yd = np.moveaxis(pool(stats),-1,0)
    mask = eligible[:,None,:,None]
    source = np.divide(yd,yy,out=np.zeros_like(yd),where=mask)[:,::-1]
    n = eligible.sum(1)
    other = (np.where(mask,source,0).sum(2,keepdims=True)-source)/(n[:,None,None,None]-1)
    def loss(coef):
        errors = np.divide(xd-coef*xy,xx,out=np.zeros_like(xx),where=mask)
        return (errors**2).sum((1,2))
    return dict(readers=[int(n.min()),int(n.max())],
                versus_zero=np.median(100*(1-loss(source)/loss(0)),0).tolist(),
                versus_others=np.median(100*(1-loss(source)/loss(other)),0).tolist())


def matched(df, readers, texts, sides, w, natural):
    groups,z = complete(df, readers, texts)
    dim = z.shape[1]
    cells = np.zeros((len(readers)*len(texts),dim,dim))
    if natural:
        stats = np.zeros((len(cells),2,5))
    cuts = np.r_[0,np.flatnonzero(np.diff(groups))+1,len(groups)]
    for lo,hi in zip(cuts,cuts[1:]):
        rows = z[lo:hi]
        if natural:
            stats[groups[lo]] = story_products(rows)
        cells[groups[lo]] = rows.T @ rows
    cells = cells.reshape(len(readers),len(texts),dim,dim)
    def pool(arr):
        return np.tensordot(np.stack([sides==0,sides==1],1).astype(float),arr,axes=(2,1))
    sums = pool(cells)
    n = sums[...,0,0].min(1)
    keep = n>=100
    out = dict(windows=len(groups),pairs=int(keep.sum()),readers=np.unique(keep.sum(1)).tolist())
    for label,cols in [('original',[0,10]),('adjusted',list(range(11)))]:
        # Only eligible halves enter either fit.
        g = sums[keep[:,None,:].repeat(2,axis=1)][:,cols]
        beta = np.linalg.solve(g[:,:,cols],g[:,:,11:])[:,-1]
        slopes = np.full((*sums.shape[:3],8),np.nan)
        slopes[keep[:,None,:].repeat(2,axis=1)] = beta
        for scale,a in [('log',1),('raw',5)]:
            np.testing.assert_allclose(beta[:,a]-beta[:,a+1],beta[:,a+2],atol=1e-8)
            out[label+' '+scale] = {name:interval(slopes[...,a+i],w) for i,name in enumerate(['after','before','difference'])}
    if natural:
        out['carry'] = carry(stats.reshape(len(readers),len(texts),2,5),pool,n>=500)
    return out


def calculate(data):
    rt, readers, ids, sides = data[:4]
    u = rt.rename(columns=dict(subj_nr='reader',sent_nr='text',word_pos='pos'))
    u['length'] = u.word.str.len()
    w = np.vstack([np.ones(54),np.random.default_rng(20261121).multinomial(54,np.full(54,1/54),1999)])
    result = {'UCL':matched(u,readers,ids,sides,w,False)}
    corpus = SUPPORT/'reading_three_tests/data/naturalstories'
    raw,_ = corpus_table(corpus,ROOT)
    profiles,_,ids = published_profiles(ROOT)
    words = pd.read_csv(corpus/'naturalstories_RTS/all_stories.tok',sep='\t',keep_default_na=False)
    words['length'] = words.word.str.len()
    df = raw[raw.WorkerId.isin(ids)].merge(words,on=['item','zone'],validate='many_to_one')
    df = df.rename(columns=dict(WorkerId='reader',item='text',zone='pos'))
    registry = pd.read_csv(ROOT/'outputs/spr/spr_crossfit_partition_registry.csv').iloc[1:]
    texts = np.arange(1,11)
    sides = np.array([[int(str(i) in row.split('|')) for i in texts] for row in registry.stories_b])
    assert sides.shape==(125,10) and (sides.sum(1)==5).all()
    w = np.vstack([np.ones(96),np.random.default_rng(111).poisson(1,(1999,96))])
    result['initial'] = {name:interval(profiles[:,k,:,:,2]-profiles[:,k,:,:,1],w[:1000])
                         for k,name in enumerate(['log','raw'])}
    result['Natural Stories'] = matched(df,ids,texts,sides,w,True)
    return result
