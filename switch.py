from pathlib import Path
import numpy as np,pandas as pd
from scipy.stats import t
root=Path.cwd()

rows=[]
for label,key in zip(['USA','South Korea','SHARE','China, individual','China, household','Mexico 2012–15','Mexico 2015–18','Mexico 2018–21'],['HRS','KHP','SHARE','CNperson','CNhh',2012,2015,2018]):
 a=np.load(root/'paired'/f'{key}.npy')
 s,u,v,w=a.transpose(2,0,1,3,4)
 for name,d in [('basic',v-s),('extended',w-u),('interaction',(w-u)-(v-s)),('combined',w-s)]:
  point=d[:,0].mean(0);r=d[:,1:]
  if len(d)==5:
   within=r.var(1,ddof=1).mean(0);between=d[:,0].var(0,ddof=1)*1.2
   h=t.ppf(.975,4*(1+within/np.maximum(between,1e-30))**2)*np.sqrt(within+between)
   lo,hi=point-h,point+h
  else:lo,hi=np.percentile(r[0],[2.5,97.5],axis=0)
  for i,c in enumerate([10,20,30]):
   for j,o in enumerate(['burden','barrier']):rows.append([label,c,o,name,point[i,j],lo[i,j],hi[i,j]])
d=pd.DataFrame(rows,columns='setting capacity outcome contrast estimate lower upper'.split())
d.to_csv('switches.csv',index=False)
d[d.contrast=='extended'].rename(columns={'estimate':'change'}).to_csv('Figure2_56.csv',index=False)
