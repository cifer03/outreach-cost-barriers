"""Reference column for Table S20, including conditional family multipliers."""
import pickle
import pandas as pd
import numpy as np
from supplement import LABELS
rows=[]
d=pd.read_csv('draws.csv')
intervals=pd.read_csv('intervals.csv')
with open('func/MX.pkl','rb') as f:_,parts=pickle.load(f)
for i,label in enumerate(LABELS):
    if i>=5:
        j=i-5
        g=pd.factorize(parts[j][1])[0]
        z=np.load(f'newMX{j}.npz')
        p,w,y,b=[z[k] for k in ('p','w','y','b')]
        n=int(np.ceil(len(g)*.2))
        cut=np.partition(p,-n,axis=1)[:,[-n]]
        a=p>cut;t=p==cut
        alloc=a+t*((n-a.sum(1))/t.sum(1))[:,None]
        mult=np.random.default_rng(20261208+12+3*j).exponential(size=(1000,g.max()+1))
    for h,key in enumerate(['high','barrier','barrier_only']):
        if i<2:
            v=d[(d.setting==label)&d.draw.between(1,400)][key]
            assert len(v)==400
            ci=np.percentile(v,[2.5,97.5])
        elif i<5:
            ci=intervals[(intervals.setting==label)&(intervals.outcome==key)][['lower','upper']].values[0]
        else:
            ev=w*[b,y,y*(b==0)][h]
            diff=alloc[3]-alloc[0] if h<2 else alloc[0]-alloc[4]
            v=100*(mult@np.bincount(g,weights=ev*diff))/(mult@np.bincount(g,weights=ev))
            ci=np.percentile(v,[2.5,97.5])
        rows.append([label,key,*ci])
pd.DataFrame(rows,columns=['setting','contrast','lo','hi']).to_csv('legacy20.csv',index=False)
