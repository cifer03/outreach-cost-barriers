"""Build the aggregate history inputs once from private arrays."""
import numpy as np, pandas as pd
from scenarios import L, M
z=[]
for l in L:
 for h in M[l]:
  x=np.load('new'+h+'.npz');w=x['w'];b=x['b']>0;y=x['y']>0
  high=x['p'][4]>(.1 if l.startswith('Mexico') else np.log1p(.1))
  for code,m in [('barrier',y),('high',b),('barrier_only',y&~b),('high_only',b&~y),('both',b&y)]:
   if w[m].sum():z.append([l,h,code,(m&(w>0)).sum(),100*np.average(high[m],weights=w[m]),100*np.average(x['p'][4,m]==0,weights=w[m])])
z=pd.DataFrame(z,columns=['sample','part','outcome','records','prior_high','prior_zero'])
z.to_csv('out/history_parts.csv',index=False)
