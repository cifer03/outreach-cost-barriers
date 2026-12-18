"""Local capacity sensitivity for barrier coverage, using out-of-fold predictions."""
import numpy as np
import pandas as pd
from supplement import LABELS

rows=[]
samples=[['HRS0'],['KHP1','KHP2','KHP3'],['SHARE'+str(i) for i in range(5)],
         ['CNperson0'],['CNhh0'],['MX0'],['MX1'],['MX2']]
for label,files in zip(LABELS,samples):
    for file in files:
        z=np.load('new'+file+'.npz')
        p,w,y,g=[z[k] for k in ['p','w','y','g']]
        ev=w*(y>0)
        for c in [19,20,21]:
            alloc=np.empty_like(p[:2])
            for group in np.unique(g):
                j=g==group
                n=int(np.ceil(j.sum()*(c/100)))
                v=p[:2,j]
                cut=np.partition(v,-n,axis=1)[:,[-n]]
                above=v>cut
                tied=v==cut
                alloc[:,j]=above+tied*((n-above.sum(1))/tied.sum(1))[:,None]
            rows.append([label,c,100*((alloc[1]-alloc[0])@ev)/ev.sum()])
pd.DataFrame(rows,columns=['setting','capacity','gain']).groupby(
    ['setting','capacity']).mean().to_csv('near_capacity.csv')
