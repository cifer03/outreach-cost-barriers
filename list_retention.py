"""Supplementary flow and retention at all three capacities. Run once per study."""
import sys
import numpy as np
import pandas as pd
from supplement import load_inputs, weights, KEYS, LABELS

def record(i,seed,pred,groups,lists):
    rows=[]
    for c in (10,20,30):
        alloc=np.empty_like(pred)
        for j,_ in groups:
            n=int(np.ceil(len(j)*(c/100)))
            for l,score in enumerate(pred[:,j]):
                cutoff=np.partition(score,-n)[-n]
                above=score>cutoff
                tied=score==cutoff
                alloc[l,j]=above+tied*((n-above.sum())/tied.sum())
        if seed==0:
            lists[i,c]=alloc
        else:
            base=lists[i,c]
            rows.append([i,c,* (100*np.minimum(alloc,base).sum(1)/base.sum(1))])
    return rows

def panel(key,m):
    korean = key == 'KHP'
    ret = []
    for idx in (range(5) if key=='SHARE' else [0]):
        lists = {}
        for seed in range(101):
            rng = np.random.default_rng(seed)
            size = m.N  # Stability used the cohort-specific cluster count.
            freq = np.bincount(rng.integers(size,size=size),minlength=size) if seed else np.ones(size)
            past = []
            for i in (range(4) if korean else [idx]):
                X,R,ok,y,alive,g,groups,fold,_ = m.D[i]
                x = X.copy()
                counts = np.ones(len(y))
                for j,h in groups:
                    x[j,1] = m.rank(X[j,1],np.ones(len(j)))
                    if korean:
                        counts[j] = freq[g[j]]
                    elif seed:
                        n = h.max()+1
                        counts[j] = np.bincount(rng.integers(n,size=n),minlength=n)[h]
                w = weights(m,R,ok,alive*counts,groups)
                pack = x,w,y,fold
                if korean:
                    if i:
                        xx,ww,yy,ff = [np.concatenate(v) for v in zip(*past)]
                    past.append(pack)
                    if not i:
                        continue
                else:
                    xx,ww,yy,ff = pack
                pred = np.zeros((2,len(y)))
                for h in np.unique(fold):
                    tr = (ff!=h)&(ww>0)
                    te = fold==h
                    for l,end in enumerate((4,6)):
                        pred[l,te] = x[te,:end] @ m.fit(xx[tr,:end],yy[tr].astype(float),ww[tr])

                ret.extend(record(i,seed,pred,groups,lists))
    return ret

def mexico(m):
    tests = m.tests
    x = tests[0]
    ids = [v.index.get_level_values(0) for v in tests]
    keys = pd.Index(np.unique(np.concatenate(ids)))
    g = pd.factorize(ids[0])[0]
    n = g.max()+1
    cols = ['age','rank','poor','adl','log','zero']
    base = ['rank','adl','poor']
    rng = np.random.default_rng(3400)
    lists = {}
    ret = []
    for seed in range(101):
        tr = x.copy()
        if seed:
            freq = np.bincount(rng.integers(n,size=n),minlength=n)
            tr = x.iloc[np.repeat(np.arange(len(x)),freq[g])].copy()
            p = m.score(tr[cols],tr.observed.astype(int),tr.factori,tr[cols])
            raw = tr.factori.to_numpy()/np.maximum(p,.01)
            tr['w'] = np.minimum(raw,np.quantile(raw[tr.observed],.99))
        tr = tr[tr.observed]
        pred = [np.zeros((2,len(v))) for v in tests]
        for h in range(5):
            a = tr[tr.fold!=h]
            for l,c in enumerate([base,base+['log','zero']]):
                z = pd.concat([v.loc[v.fold==h,c] for v in tests])
                target = a.bar.gt(0) if l<2 else a.bur.gt(.1)
                scores = m.score(a[c],target.astype(int),a.w,z)
                start = 0
                for i,v in enumerate(tests):
                    mask = v.fold.eq(h).to_numpy()
                    pred[i][l,mask] = scores[start:start+mask.sum()]
                    start += mask.sum()
        for i,v in enumerate(tests):

            ret.extend(record(i,seed,pred[i][:2],[(np.arange(len(v)),None)],lists))
    return ret

if __name__=='__main__':
    k=sys.argv[1]
    m=load_inputs(k)
    flow=[]
    if k=='MX':
        for i,t in enumerate(m.tests):
            flow.append([i,len(t),t.bar.notna().sum(),t.observed.sum()])
        rows=mexico(m)
    else:
        for i,d in enumerate(m.D):
            if k=='KHP' and i==0:continue
            y=m.data[i][2].access if k in ('KHP','SHARE') else m.d.out
            flow.append([i,len(y),y.notna().sum(),d[2].sum()])
        rows=panel(k,m)
    f=pd.DataFrame(flow,columns=['i','eligible','known','paired'])
    r=pd.DataFrame(rows,columns=['i','capacity','S3','S4'])
    for d in [f,r]:
        d['setting']=[LABELS[5+i if k=='MX' else KEYS.index(k)] for i in d.i]
        d.drop(columns='i',inplace=True)
    agg='sum' if k=='KHP' else 'mean'
    f.groupby('setting').agg(agg).to_csv('flow_'+k+'.csv')
    r.groupby(['setting','capacity']).mean().to_csv('list_'+k+'.csv')
