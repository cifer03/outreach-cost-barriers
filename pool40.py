import pandas as pd,numpy as np
from scipy.stats import t
rows=[]
for k in ['CN','EU']:
 a=pd.read_csv(k+'40.csv');x=a[a.seed>0];p=a[a.seed==0]
 assert np.isfinite(a).all().all()
 print(k,x.changes.describe().to_dict(),x.filter(like='line_').shape)
 for c in [10,20,30]:
  for r in ['fixed','revised']:
   col=r+str(c);m=p[col].mean()
   if k=='CN':lo,hi=x[col].quantile([.025,.975])
   else:
    v=x.groupby('imp')[col].var().mean();u=p[col].var()*1.2
    hw=t.ppf(.975,4*(1+v/u)**2)*np.sqrt(v+u);lo,hi=m-hw,m+hw
   rows.append([k,c,r,m,lo,hi])
out=pd.DataFrame(rows,columns='study capacity line change low high'.split());out.to_csv('summary40.csv',index=False);print(out.round(3))
