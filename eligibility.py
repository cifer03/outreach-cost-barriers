import numpy as np,pandas as pd,sys,docx
from scipy.stats import norm
from pathlib import Path
P=Path.cwd()
a=pd.read_csv(P/'MX_allocation.csv').set_index(['window','capacity'])
t=pd.read_csv(P/'MX_tests.csv').query('test=="yield"').copy()
assert len(a)==12 and len(t)==36 and t.reps.eq(3000).all()
p=2*norm.sf(abs(t.estimate/t.se));ix=np.argsort(p)
np.testing.assert_allclose(p,t.p)
t['adjusted']=np.minimum(1,np.maximum.accumulate(p[ix]*np.arange(36,0,-1)))[np.argsort(ix)]
np.testing.assert_allclose(t.adjusted,t.holm36)
def fmt(x,n=2):return f'{x:.{n}f}'.replace('-','−').replace('.','·')
rows=[]
for (w,c),v in a.iterrows():
 row=[w[:5].replace('-','–')+w[-2:],str(c)+'%',str(int(v.slots))]
 for h in ['B-A','C-A','B-C']:
  b,=t[(t.window==w)&(t.capacity==c)&(t.contrast==h)].itertuples()
  assert abs(v[h[0]+'_rate']-v[h[2]+'_rate']-b.estimate)<1e-8
  row.extend([fmt(b.estimate)+'\n('+fmt(b.lo)+' to '+fmt(b.hi)+')',fmt(b.adjusted,3)])
 row.append(fmt(100*(v.B_zero_slots-v.C_zero_slots)/v.slots))
 rows.append(row)
assert min(t.adjusted)>.05
for j in [3,5,9]:
 x=[float(r[j].split()[0].replace('·','.')) for r in rows];print(min(x),max(x))
