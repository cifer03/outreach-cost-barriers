"""Private calculations for fixed-list inference, list stability and main contrasts."""
from pathlib import Path
import os
import tempfile
import runpy
from types import SimpleNamespace
import numpy as np
import pandas as pd
from scipy.special import expit
from scipy.stats import t

ROOT = Path.cwd()
HERE = Path(__file__).resolve().parent
KEYS = ['HRS','KHP','SHARE','CNperson','CNhh','2012','2015','2018']
LABELS = ['USA','South Korea','SHARE','China, individual','China, household',
          'Mexico 2012–15','Mexico 2015–18','Mexico 2018–21']


def load_inputs(key):
    # The study scripts write an original-sample file on import. Isolate it
    # from all full-run results and keep the survey archives read-only.
    os.environ['B'] = '0'
    os.environ['WORKERS'] = '1'
    with tempfile.TemporaryDirectory(dir=ROOT) as folder:
        for src in [*ROOT.glob('*.zip'), ROOT/'raw73', ROOT/'review']:
            if src.exists():
                (Path(folder)/src.name).symlink_to(src.resolve())
        try:
            os.chdir(folder)
            m = SimpleNamespace(**runpy.run_path(str(HERE / (key + ".py")), run_name="__main__"))
            if key == 'MX':
                waves = {w:m.wave(w) for w in (12,15,18,21)}
                m.tests = [m.evaluate(waves[w],waves[w+3],w,'inc','original') for w in (12,15,18)]
            return m
        finally:
            os.chdir(ROOT)


def select(score):
    n = len(score)
    slots = int(np.ceil(.2*n))
    cutoff = np.sort(score)[-slots]
    above = score > cutoff
    tied = score == cutoff
    if not tied.any() or not np.isfinite(score).all():
        raise ValueError('Non-finite score')
    return above.astype(float) + tied * ((slots-above.sum())/tied.sum())


def weights(m, R, observed, counts, groups):
    w = np.zeros(len(R))
    for j,_ in groups:
        p = expit(R[j] @ m.fit(R[j],observed[j].astype(float),counts[j]))
        v = 1/np.maximum(p,1e-6)
        reps = (counts[j]*observed[j]).astype(int)
        w[j] = reps*np.minimum(v,np.quantile(np.repeat(v,reps),.99))
    return w


def contributions(diff,y,w,wb,groups):
    return [np.array([np.bincount(h,weights=z[j]) for z in
                      (w*y*diff,w*y,wb*y*diff,wb*y)]).T for j,h in groups]


def fixed_boot(parts, linked_size=None, *, per_draw=False):
    rng = np.random.default_rng(8051)
    ans = []
    def multiplicity(n):
        return np.bincount(rng.integers(n,size=n),minlength=n) if b else np.ones(n)
    for b in range(2001):
        # KHP v4 uses one seed per linked-family draw. MHAS retains its continuous stream.
        if per_draw:
            rng = np.random.default_rng(b)
        common = multiplicity(linked_size) if linked_size else None
        values = []
        for groups in parts:
            u = sum((common[:len(x)] if linked_size else multiplicity(len(x))) @ x for x in groups)
            if np.any(u[1::2] == 0):
                raise ValueError('Empty case denominator in fixed-list bootstrap')
            values.append(100*u[::2]/u[1::2])
        ans.append(values)
    return np.array(ans)


def pooled(a):
    m = a.shape[1]
    point = a[0].mean(0)
    within = a[1:].var(0,ddof=1).mean(0)
    between = (1+1/m)*a[0].var(0,ddof=1) if m>1 else 0.
    df = (m-1)*(1+within/np.maximum(between,1e-30))**2 if m>1 else np.inf
    return point,np.sqrt(within+between),df


def stability(base,refits,zero):
    out = []
    for mask in (zero,~zero):
        original = base[:,mask].sum(1)
        if (original <= 0).any():
            raise ValueError('No original places in subgroup')
        out.extend(100*np.minimum(refits[:,:,mask],base[:,mask]).sum(2).mean(0)/original)
    return out


def panel(key,m):
    korean = key == 'KHP'
    parts,ret = [],[]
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
                for j,_ in groups:
                    for l in range(2):
                        pred[l,j] = select(pred[l,j])
                lists.setdefault(i,[]).append(pred)
                if seed==0:
                    known = (m.data[i][2].access if key in ('KHP','SHARE') else m.d.out).notna().values
                    assert np.all(known>=ok)
                    wb = weights(m,R,known,alive,groups)
                    clusters = [(np.arange(len(y)),g)] if korean else groups
                    parts.append(contributions(pred[1]-pred[0],y,w,wb,clusters))
        for i,draws in lists.items():
            ret.append(stability(draws[0],np.array(draws[1:]),m.D[i][0][:,5]==1))
    a = fixed_boot(parts,m.N if korean else None,per_draw=korean)
    if korean:
        a = a.mean(1,keepdims=True)
    return a,np.mean(ret,axis=0)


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
    lists = [[] for v in tests]
    parts,sd = [],[]
    for seed in range(101):
        tr = x.copy()
        if seed:
            freq = np.bincount(rng.integers(n,size=n),minlength=n)
            tr = x.iloc[np.repeat(np.arange(len(x)),freq[g])].copy()
            p = m.score(tr[cols],tr.observed.astype(int),tr.factori,tr[cols])
            raw = tr.factori.to_numpy()/np.maximum(p,.01)
            tr['w'] = np.minimum(raw,np.quantile(raw[tr.observed],.99))
        tr = tr[tr.observed]
        pred = [np.zeros((2 if seed else 4,len(v))) for v in tests]
        for h in range(5):
            a = tr[tr.fold!=h]
            for l,c in enumerate([base,base+['log','zero']]*(1 if seed else 2)):
                z = pd.concat([v.loc[v.fold==h,c] for v in tests])
                target = a.bar.gt(0) if l<2 else a.bur.gt(.1)
                scores = m.score(a[c],target.astype(int),a.w,z)
                start = 0
                for i,v in enumerate(tests):
                    mask = v.fold.eq(h).to_numpy()
                    pred[i][l,mask] = scores[start:start+mask.sum()]
                    start += mask.sum()
        for i,v in enumerate(tests):
            s = np.array([select(q) for q in pred[i]])
            lists[i].append(s[:2])
            if seed:
                continue
            known = v.bar.notna()
            p = m.score(v[cols],known.astype(int),v.factori,v[cols])
            raw = v.factori.to_numpy()/np.maximum(p,.01)
            wb = np.minimum(raw,np.quantile(raw[known],.99))*known.to_numpy()
            y = v.bar.gt(0).to_numpy(float)
            parts.append(contributions(s[1]-s[0],y,v.w.to_numpy(),wb,
                                       [(np.arange(len(v)),keys.get_indexer(ids[i]))]))
            cluster = pd.factorize(ids[i])[0]
            mult = np.random.default_rng(20261208+12+3*i).exponential(size=(1000,cluster.max()+1))
            def change(case,diff):
                w = v.w.to_numpy()*case
                return 100*(mult@np.bincount(cluster,weights=w*diff))/(mult@np.bincount(cluster,weights=w))
            sd.append(np.std(change(v.bur.gt(.1).to_numpy(),s[3]-s[2])-change(y,s[1]-s[0]),ddof=1))
    ret = [stability(q[0],np.array(q[1:]),v.zero.to_numpy()>0) for q,v in zip(lists,tests)]
    return fixed_boot(parts,len(keys)),ret,sd


def generate(key):
    if ROOT.is_relative_to(HERE):
        raise SystemExit('Run outside the repository in a private input directory')
    m = load_inputs(key)
    if key=='MX':
        draws,ret,sd = mexico(m)
    else:
        draws,r = panel(key,m)
        ret,sd = [r],[]
    np.savez(ROOT/f'fixed_{key}.npz',draws=draws,ret=ret,sd=sd)


def combine():
    primary,ret,barriers = [],[],[]
    for i,(key,label) in enumerate(zip(KEYS,LABELS)):
        mx = key.isdigit()
        j = i-5 if mx else 0
        with np.load('fixed_'+('MX' if mx else key)+'.npz') as z:
            ret.append([('MX'+key if mx else key),*z['ret'][j]])
            a = z['draws']
            if mx:
                a = a[:,j:j+1]
                mx_sd = z['sd'][j]
        if key=='SHARE':
            point,se,df = pooled(a)
            width = t.ppf(.975,df)*se
            lower,upper = point-width,point+width
        else:
            point = a[0,0]
            lower,upper = np.percentile(a[1:,0],[2.5,97.5],axis=0)
        barriers.append([label,*point,*lower,*upper])
        b = np.load(ROOT/'paired'/(key+'.npy'))
        required = {'HRS':2000,'KHP':2000,'SHARE':200,'CNperson':400,'CNhh':400}.get(key,1000)
        if b.shape!=(5 if key=='SHARE' else 1,required+1,4,3,2):
            raise ValueError(f'{key}: full paired draws required')
        high = b[:,:,3,1,0]-b[:,:,2,1,0]
        barrier = b[:,:,1,1,1]-b[:,:,0,1,1]
        np.testing.assert_allclose(point[0],barrier[:,0].mean(),atol=1e-7,rtol=0)
        count = {'HRS':1000,'KHP':400}.get(key,required)
        estimate,se,df = pooled((high-barrier)[:,:count+1].T)
        if mx:
            se = mx_sd
        width = t.ppf(1-.025/8,df)*se
        primary.append([label,high[:,0].mean(),barrier[:,0].mean(),estimate,se,df,
                        estimate-width,estimate+width,2*t.sf(abs(estimate/se),df)])
    d = pd.DataFrame(primary,columns='label high access estimate se df lower upper p'.split())
    ix = np.argsort(d.p.to_numpy())
    d.loc[ix,'holm'] = np.minimum(1,np.maximum.accumulate(d.p.to_numpy()[ix]*np.arange(8,0,-1)))
    d.to_csv('contrast13.csv',index=False)
    pd.DataFrame(ret,columns='study zero3 zero4 positive3 positive4'.split()).to_csv('retention.csv',index=False)
    pd.DataFrame(barriers,columns='setting paired_pp expanded_pp pair_lo exp_lo pair_hi exp_hi'.split()).to_csv('fixed_lists.csv',index=False)


if __name__ == '__main__':
    import sys
    if len(sys.argv)!=2 or sys.argv[1] not in KEYS[:5]+['MX','combine']:
        raise SystemExit('Expected HRS, KHP, SHARE, CNperson, CNhh, MX or combine')
    if sys.argv[1]=='combine':
        combine()
    else:
        generate(sys.argv[1])

