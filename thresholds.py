"""Alternative financial outcomes, holding the poverty lines fixed."""
import os,pickle
import numpy as np
import pandas as pd
from pathlib import Path
from scipy.special import expit,logit
from scipy.stats import t
from multiprocessing import get_context
from supplement import pooled

def one(job):
    idx,seed=job
    rng=np.random.default_rng(seed)
    n0=4173 if key=='CNhh' else N
    freq=np.bincount(rng.integers(n0,size=n0),minlength=n0) if seed else np.ones(N)
    history=[]; results=[]
    for i in (range(4) if key=='KHP' else [idx]):
        X,R,ok,y,alive,g,groups,fold,b=D[i]
        x=X.copy();m=np.ones(len(x));w=np.zeros(len(x))
        for j,h in groups:
            if key=='KHP':m[j]=freq[g[j]]
            elif seed:
                size=h.max()+1
                m[j]=np.bincount(rng.integers(size,size=size),minlength=size)[h]
            x[j,1]=rank(X[j,1],m[j])
            v=1/np.maximum(expit(R[j]@fit(R[j],ok[j].astype(float),alive[j]*m[j])),1e-6)
            w[j]=m[j]*ok[j]*np.minimum(v,np.quantile(np.repeat(v,(ok[j]*m[j]).astype(int)),.99))
        pack=x,w,b,fold
        if key=='KHP':
            train=[np.concatenate(z) for z in zip(*history)] if history else None
            history.append(pack)
            if not i:continue
        else:train=pack
        xx,ww,bb,tt=train
        gains=[]
        for target in (1,2):
            pred=np.empty(len(y));cov=[]
            for end in (4,6):
                for h in np.unique(fold):
                    tr=(tt!=h)&(ww>0);te=fold==h
                    pred[te]=x[te,:end]@fit(xx[tr,:end],bb[tr,target].astype(float),ww[tr])
                selected=np.zeros((3,len(y)))
                for j,_ in groups:
                    _,ix=np.unique(-pred[j],return_inverse=True)
                    cnt=np.bincount(ix,weights=m[j])
                    need=np.ceil(m[j].sum()*np.array([.1,.2,.3]))
                    selected[:,j]=np.clip((need[:,None]-(cnt.cumsum()-cnt))/np.maximum(1,cnt),0,1)[:,ix]
                ev=w*b[:,target]
                cov.append(100*(selected@ev)/ev.sum())
            gains.append(cov[1]-cov[0])
        results.append(gains)
    return np.mean(results,axis=0)

def summarize():
    rows=[]
    for k,count in jobs.items():
        arr=np.load(k+'_coverage.npy').reshape(5 if k=='SHARE' else 1,-1,5,3,3)[:,:count+1]
        add=np.load(k+'_thresholds.npy')
        high=arr[:,:,3,:,0]-arr[:,:,2,:,0]
        barrier=arr[:,:,1,:,1]-arr[:,:,0,:,1]
        for label,x in [('gap10',high-barrier),('gap25',add[:,:,0]-barrier),('gapSPL',add[:,:,1]-barrier),('SPL-10',add[:,:,1]-high),('SPL-25',add[:,:,1]-add[:,:,0])]:
            for j,c in enumerate((10,20,30)):
                a=x[:,:,j].T;v,se,df=pooled(a)
                l,h=np.percentile(a[1:],[2.5,97.5]) if len(arr)==1 else v+np.array([-1,1])*t.ppf(.975,df)*se
                rows.append([k,c,label,v,l,h,2*t.sf(abs(v/se),df)])
    pd.DataFrame(rows,columns='study capacity contrast estimate lower upper p'.split()).to_csv('thresholds.csv',index=False)

jobs={'HRS':1000,'KHP':400,'CNhh':400,'SHARE':200}
if __name__=='__main__':
    import sys
    if sys.argv[1:] == ['combine']:summarize()
    else:
        for key,count in jobs.items():
            with open(Path('func')/(key+'.pkl'),'rb') as f:N,D=pickle.load(f)
            s=Path(__file__).with_name(key+'.py').read_text()
            exec(s[s.index('def fit('):s.index('def run(')])
            with get_context('fork').Pool(int(os.getenv('WORKERS',2))) as pool:
                a=pool.map(one,[(j,i) for j in range(len(D) if key=='SHARE' else 1) for i in range(count+1)])
            np.save(key+'_thresholds.npy',np.array(a).reshape(-1,count+1,2,3))
            print('Completed',key,flush=True)
