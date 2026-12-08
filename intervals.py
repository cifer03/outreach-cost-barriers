from pathlib import Path
import numpy as np,pandas as pd
from scipy.stats import t
root=Path.cwd()
d=pd.read_csv(root/'draws.csv');rows=[]
for name,g in d.groupby('setting',sort=False):
 for key in ['high','barrier','barrier_only','gap']:
  a=g.pivot(index='draw',columns='imp',values=key).to_numpy()
  v=a[0].mean();b=a[1:];n=np.isfinite(b).sum();m=b.shape[1]
  se2=np.nanvar(b,axis=0,ddof=1).mean()
  df=np.inf
  if m>1:
   between=(1+1/m)*a[0].var(ddof=1);df=(m-1)*(1+se2/max(1e-30,between))**2;se2+=between
  if key=='gap' or m>1:
   w=np.sqrt(se2)*t.ppf(1-.025/(8 if key=='gap' else 1),df);lo,hi=v-w,v+w
  else:lo,hi=np.nanpercentile(b,[2.5,97.5])
  rows.append([name,key,v,lo,hi,len(b),m,n])
r=pd.DataFrame(rows,columns='setting outcome estimate lower upper draws imputations valid'.split());r.to_csv(root/'intervals.csv',index=False)
if __name__=='__main__':print(r.round(2).to_string(index=False))
