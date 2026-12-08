
from pathlib import Path
import pandas as pd,numpy as np,zipfile,io,glob,sys
from scipy.special import expit,logit
from scipy.stats import t
data=[];extra=[];flow=[];D=[];N=1
study="CHARLS"
import pandas as pd,numpy as np,io,zipfile
def read(f,n,cols):
 with zipfile.ZipFile(f) as z:
  return pd.read_stata(io.BytesIO(z.read(n+'.dta')),columns=['ID']+cols,convert_categoricals=False).set_index('ID',verify_integrity=True)
items=['dressa','batha','eata','beda','toilta']
cols=items+['agey','oophos1y','oopdoc1m','hosp1y','doctor1m']
h=read('H_CHARLS_D_Data.zip','H_CHARLS_D_Data',[f'r{w}{k}' for w in [2,3] for k in cols]+[f'hh{w}itot' for w in [2,3]]+[f'h{w}hhres' for w in [2,3]])
waves=[]
for w,f in [(2,'CHARLS2013_Dataset.zip'),(3,'CHARLS2015r.zip')]:
 d=read(f,'Health_Care_and_Insurance',['householdID','communityID','ed001','ed002','ed003','ee001','ee002']).join(h.rename(columns={f'r{w}{k}':k for k in cols}))
 d['inc']=d[f'hh{w}itot']
 d['size']=d[f'h{w}hhres']
 d['adl']=d[items].eq(1).any(axis=1).where(d[items].isin([0,1]).all(axis=1))
 op=d.ed003.eq(3).where(d.ed003.between(1,9)&d.ed001.eq(2)&d.ed002.eq(1)).mask(d.ed001.eq(1)|(d.ed001.eq(2)&d.ed002.eq(2)),False)
 ip=d.ee002.eq(1).where(d.ee002.between(1,6)&d.ee001.eq(1)).mask(d.ee001.eq(2)&d.ee002.isna(),False)
 d['cost']=(op.eq(True)|ip.eq(True)).where((op.notna()&ip.notna())|op.eq(True)|ip.eq(True))
 d['ip']=ip
 d['oop']=d.oophos1y.where(d.oophos1y.ge(0)).mask(d.hosp1y.eq(0),0)+12*d.oopdoc1m.where(d.oopdoc1m.ge(0)).mask(d.doctor1m.eq(0),0)
 g=d.groupby('householdID')
 ok=d.inc.gt(0)&d['size'].eq(g.oop.transform('count'))&d['size'].eq(g.oop.transform('size'))&g.inc.transform('min').eq(g.inc.transform('max'))
 d['ratio']=(g.oop.transform('sum')/d.inc).where(ok)
 print(w,len(d),d.agey.count(),d.cost.count(),d.ratio.count(),d.adl.sum(),d.ed001.value_counts().to_dict(),d.ed002.value_counts().to_dict())
 waves.append(d)
h2=read('H_CHARLS_D_Data.zip','H_CHARLS_D_Data',['ragender']+[f'r{w}{k}' for w in [2,3] for k in ['shlta','dentst1y','oopden1y']])
rows=[]
stress=[]
for w,f in [(2,'CHARLS2013_Dataset.zip'),(3,'CHARLS2015r.zip')]:
 a=waves[w-2].join(h2).join(read(f,'Health_Care_and_Insurance',[f'ef002_{i}_' for i in range(1,4)]+[f'ef001s{i}' for i in range(1,8)]+[f'ef003_{i}_' for i in range(1,4)]+[f'ef003_1_{i}_' for i in range(1,4)]))
 a['srh']=a[f'r{w}shlta']
 g=a.householdID
 def total(x):
  return x.groupby(g).transform('sum').where(x.groupby(g).transform('count').eq(a['size']))
 valid=a.filter(regex='^ef001s').isin(range(1,8)).any(axis=1)
 meds=[]
 for i in [1,2,3]:
  flag=a[f'ef003_{i}_'];amt=a[f'ef003_1_{i}_']
  v=amt.where(flag.eq(1)&amt.ge(0)).mask(flag.eq(2),0)
  print(w,i,'no cost skipped',int((a[f'ef002_{i}_'].eq(2)&flag.isna()&a[f'ef001s{i}'].eq(i)).sum())); v=v.mask(a[f'ef002_{i}_'].eq(2)&flag.isna()&amt.isna(),0);meds.append(v.mask(valid&~a[f'ef001s{i}'].eq(i),0))
 med=pd.concat(meds,axis=1)
 dent=a[f'r{w}oopden1y'];dent=dent.where(dent.ge(0)).mask(a[f'r{w}dentst1y'].eq(0),0)
 a['drugpos']=med.gt(0).any(axis=1).groupby(g).transform('max')
 a['dentpos']=dent.gt(0).groupby(g).transform('max')
 a['no_use']=(a.doctor1m.eq(0)&a.hosp1y.eq(0)).groupby(g).transform('min')
 a['drug']=total(med.sum(axis=1,min_count=3))
 a['dental']=total(dent)
 a['expanded']=a.ratio+(12*a.drug+a.dental)/a.inc
 a['expanded']=(a.oop+12*med.sum(axis=1,min_count=3)+dent)/a.inc.where(a.inc.gt(0))
 a['ratio']=a.oop/a.inc.where(a.inc.gt(0))
 d=a[a.agey.between(60,120)&a.srh.between(1,5)&a.ragender.isin([1,2])].dropna(subset=['ratio','cost','adl','hosp1y'])
 d=d.dropna(subset=['expanded']).copy()
 x=d[d.cost.eq(False)].copy()
 print(w,len(d),len(x),x.ratio.eq(0).sum(),x.expanded.eq(0).sum(),x.no_use[x.ratio.eq(0)].sum())
 if w==2:
  x['out']=waves[1].cost
  base=x.copy()
d=base
v=a[a.expanded.notna()&a.inc.gt(0)&a['size'].gt(0)].copy()
net=v.inc*(1-v.expanded)/v['size']/365
conv=4.15/1.02/1.016
line=max(2.15*conv,1.15*conv+.5*net.median())
print('CN reference respondents',len(v),'Daily threshold',line)
q=v.expanded.reindex(d.index);daily=(v.inc/v['size']/365).reindex(d.index)
g=pd.factorize(d.communityID)[0];N=g.max()+1;ff=np.random.default_rng(71).permutation(N)[g]%5
inc=(d.inc/d['size']).values
X=np.column_stack([np.ones(len(d)),inc,d.adl.astype(float),d.srh.ge(4),np.log1p(d.expanded),d.expanded.eq(0)])
R=np.column_stack([X[:,[0,2,3]],np.log1p(d.ratio),d.ratio.eq(0),np.log(inc/np.median(inc)),(d.agey-70)/10,d.ragender,d.hosp1y]).astype(float)
ok=(q.notna()&d.out.notna()).to_numpy();y=d.out.eq(True).to_numpy(float)
assert ok.sum()==1423 and y[ok].sum()==70 and g.min()>=0
b=np.column_stack([q>.1,q>.25,(q>0)&(q*daily>.4*(daily-line))])
D=[(X,R,ok,y,np.ones(len(d)),g,[(np.arange(len(d)),g)],ff,b)]
def fit(x,y,w,offset=False):
 b=np.zeros(x.shape[1]);b[0]=logit(np.clip(w@y/w.sum(),.00001,.99999))
 pen=np.eye(len(b));pen[0,0]=0
 if offset:pen*=1e-7
 for it in range(20):
  p=expit(x@b);step=np.linalg.solve((x.T*(w*p*(1-p)))@x+pen,x.T@(w*(y-p))-pen@b)
  b+=step/max(1,abs(step).max()/3)
  if abs(step).max()<1e-6:break
 return b
def rank(y,m):
 _,g=np.unique(y,return_inverse=True);n=np.bincount(g,weights=m);return ((n.cumsum()-.5*n)/m.sum())[g]
def run(arg):
 idx,seed=arg;rng=np.random.default_rng(seed);past=[];out=[]
 freq=np.bincount(rng.integers(4173,size=4173),minlength=N) if seed else np.ones(N)
 for i in (range(4) if study=="KHP" else [idx]):
  X,R,ok,y,alive,g,groups,ff,b=D[i];n=len(y);m=np.ones(n)
  for j,h in groups:
   if study=="KHP":m[j]=freq[g[j]]
   elif seed:
    L=h.max()+1;m[j]=np.bincount(rng.integers(L,size=L),minlength=L)[h]
  for mode in [0]:
   x=X.copy();w=np.zeros(n);u=m*(X[:,4]<=np.log1p(.25)) if mode else m
   for j,h in groups:
    x[j,1]=rank(X[j,1],u[j]);p=expit(R[j]@fit(R[j],ok[j].astype(float),alive[j]*u[j]));v=1/np.maximum(p,1e-6);w[j]=u[j]*ok[j]*np.minimum(v,np.quantile(np.repeat(v,(ok[j]*u[j]).astype(int)),.99))
   pack=(x,w,y,b,ff)
   if study=="KHP":
    if i:train=[np.concatenate(z) for z in zip(*past)]
    past.append(pack)
    if not i:continue
   else:train=pack
   xx,ww,yy,bb,tt=train

   pred=np.zeros((8,n))
   for h in np.unique(ff):
    tr=(tt!=h)&(ww>0);te=ff==h
    for l in range(4):
     end=4+2*(l%2);target=yy if l<2 else bb[:,l//2-1]
     pred[l,te]=x[te,:end]@fit(xx[tr,:end],target[tr].astype(float),ww[tr])
   pred[4]=X[:,4]
   sel=np.empty((5,3,n))
   for j,h in groups:
    for l in range(5):
     _,ix=np.unique(-pred[l,j],return_inverse=True);c=np.bincount(ix,weights=u[j])
     sel[l][:,j]=np.clip((np.ceil(u[j].sum()*np.array([.1,.2,.3]))[:,None]-(c.cumsum()-c))/np.maximum(1,c),0,1)[:,ix]
   assert np.allclose(sel@u,(sel@u)[0])

   ev=np.array([b[:,0],y,y*(b[:,0]==0)])*w
   out.append(100*(sel@ev.T)/np.where(ev.sum(1)>0,ev.sum(1),np.nan))
 return np.mean(out,axis=0)
import os
from multiprocessing import get_context
B=int(os.getenv("B",0))
with get_context("fork").Pool(int(os.getenv("WORKERS",2))) as pool:
 np.save("CNperson_coverage.npy",pool.map(run,[(i,j) for i in range(5 if study=="SHARE" else 1) for j in range(B+1)]))
