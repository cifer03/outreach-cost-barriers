import numpy as np,pandas as pd
from pathlib import Path
import sys
root=Path.cwd()
(root/'paired').mkdir(exist_ok=True)

mx=pd.read_csv('MX_coverage.csv')
rows=[];f=[]
for label,key in zip(['USA','South Korea','SHARE','China, individual','China, household','Mexico 2012–15','Mexico 2015–18','Mexico 2018–21'],['HRS','KHP','SHARE','CNperson','CNhh',2012,2015,2018]):
 if isinstance(key,int):
  z=mx[mx.start==key]
  a=z[['S3','S4','S5','S6','S2']].to_numpy().reshape(1,-1,3,3,5).transpose(0,1,4,2,3)
 else:a=np.load(key+'_coverage.npy').reshape(5 if key=='SHARE' else 1,-1,5,3,3)
 np.save(root/"paired"/f"{key}.npy",a[:,:,:4,:,:2])
 for i,arr in enumerate(a,1):
  for j,v in enumerate(arr):
   s,t,u,w,r=v[:,1]
   rows.append([label,i,j,w[0]-s[0],w[1]-s[1],s[2]-r[2],w[0]-u[0]-t[1]+s[1]])
 for c,cap in enumerate([10,20,30]):
  for o,name in enumerate(['burden','barrier']):
   f.append([label,cap,name,(a[:,0,3,c,o]-a[:,0,1,c,o]).mean()])
d=pd.DataFrame(rows,columns='setting imp draw high barrier barrier_only gap'.split())
d.to_csv('draws.csv',index=False)
