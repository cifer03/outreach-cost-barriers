
from pathlib import Path
import pandas as pd,numpy as np,zipfile,io,glob,sys
from scipy.special import expit,logit
from scipy.stats import t
data=[];extra=[];flow=[];D=[];N=1
study="KHP"

def analyse(label,i,d,key):
 a=d.loc[d.cost.eq(False)].copy()
 kr=key=='HHID'
 if False: print(label,a.HS_SRH.value_counts(dropna=False).to_dict(),a.INGUN.value_counts(dropna=False).head().to_dict(),a.function.isna().sum(),flush=True)
 a['age']=int(label)-a.BIRTH_Y if kr else a.age_int
 a['func']=a.function.gt(1).where(a.function.notna()) if kr else a.lim
 a['hospital']=a.INGUN.gt(0).where(a.INGUN.ge(0)) if kr else a.hosp
 a['hh']=a[key]
 data.append((label,i,a['hh age func hospital srh country y oop spl proxy income evt obs wt access'.split()]))
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
import zipfile,io
import pandas as pd,numpy as np
rows=[];diff=[]
def calc(label,i,d,key,f):
 d=d.copy();d['new']=(d.oop>0)&(d.oop>.4*(d.y-d.spl))
 d['rankinc']=(d.groupby('country').y.rank()-.5)/d.groupby('country').y.transform('size')
 d['access']=f.access;d['incident']=d.access.where(d.cost.eq(False))
 d['old']=d.oop>.1*d.y
 d['obs']=d.access.notna()
 d['g']=2*d.new.astype(int)+d.old.astype(int)
 keep=d.groupby('country').obs.agg(['sum','mean'])
 d=d[d.country.isin(keep[(keep['sum']>=100)&(keep['mean']>.05)].index)].copy()
 kr=key=='HHID'
 age=int(label)-d.BIRTH_Y if kr else d.age_int
 x=np.column_stack([age,age**2,d.SEX if kr else d.gender,d.function if kr else d.lim,d.INGUN.fillna(0).gt(0) if kr else d.hosp,d.cost,pd.get_dummies(d.srh),pd.get_dummies(d.country)]).astype(float)
 x=np.nan_to_num(x)
 p=LogisticRegression(max_iter=500).fit(StandardScaler().fit_transform(np.c_[x,d.rankinc,np.log(d.y),pd.get_dummies(d.g)]),d.obs).predict_proba(StandardScaler().fit_transform(np.c_[x,d.rankinc,np.log(d.y),pd.get_dummies(d.g)]))[:,1]
 d['wt']=1/p;d['wt']=d.wt.clip(upper=d.loc[d.obs,'wt'].quantile(.99))
 pct=np.arange(1,51)
 scores=[d.oop/d.y,(d.oop/(d.y-d.spl)).mask(d.y<=d.spl,np.inf).mask(d.oop.eq(0),0),-d.y,d.cost.astype(float)]
 d['oldscore'],d['proxy'],d['income']=scores[:3]
 d['evt']=d.access.eq(True)*d.wt
 analyse(label,i,d,key)
K={}
for w,t,cpi in zip(range(2020,2025),'bcdef',[100,102.5,107.72,111.59,114.18]):
 path=next((Path(f'KHP{sep}{w}_sas.zip') for sep in ['+',' ','_'] if Path(f'KHP{sep}{w}_sas.zip').exists()),None)
 if path is None:raise FileNotFoundError(f'KHP+{w}_sas.zip')
 z=zipfile.ZipFile(path)
 def load(m):
  a=pd.read_sas(io.BytesIO(z.read(t+'_'+m+'.sas7bdat')),format='sas7bdat')
  a.columns=a.columns.str.upper()
  return a
 h=load('hh').set_index('HHID',verify_integrity=True);a=load('ind').set_index('PIDWON',verify_integrity=True)
 h=h[h.H_INC_TOT.notna()&h.H_OOP.ge(0)&h.FAM_N.gt(0)&h.H_WGC.gt(0)].copy()
 h['y']=h.H_INC_TOT*10000/h.FAM_N/365;h['oop']=h.H_OOP/h.FAM_N/365
 v=(h.y-h.oop).sort_values();wt=(h.H_WGC*h.FAM_N).loc[v.index];m=v.iloc[wt.cumsum().searchsorted(wt.sum()/2)]
 c=992.07*cpi/97.645;h['spl']=max(2.15*c,1.15*c+.5*m)
 d=a.join(h[['y','oop','spl']],on='HHID')
 d['cost']=d.AH1_1_D.eq(1).where(d.AH1.eq(1)&d.AH1_1_D.isin([1,2])).mask(d.AH1.isin([2,3]),False)
 d=d[(w-d.BIRTH_Y).between(60,120)&d.y.gt(0)&d.cost.notna()].copy()
 d['country']=1;d['function']=d.HS_EQ3.where(d.HS_EQ3.isin([1,2,3]))
 d['srh']=d.HS_SRH;K[w]=d
 if w>2020:
  f=pd.DataFrame(dict(access=a.AH1_1_D.eq(1).where(a.AH1.eq(1)&a.AH1_1_D.isin([1,2])).mask(a.AH1.isin([2,3]),False),srh=a.HS_SRH))
  calc(str(w-1),1,K[w-1],'HHID',f)
 print(w,flush=True)

for w in range(2021,2025):
 d=K[w];extra.append((d.oop/d.y,(d.oop.gt(0)&d.oop.gt(.4*(d.y-d.spl))).where(d.spl.notna())))
parent={}
def root(x):
 while parent.setdefault(x,x)!=x:
  parent[x]=parent[parent[x]];x=parent[x]
 return x
for l,i,a in data[:4]:
 for p,h in zip(a.index,a.hh):parent[root(('p',p))]=root(('h',h))
ids=pd.factorize(pd.Series([root(('p',p)) for _,_,a in data[:4] for p in a.index]))[0];N=ids.max()+1
fold=np.random.default_rng(71).permutation(N)%5
sets=[];start=0
for label,i,a in data:
 kr='-' not in label
 if kr:g=ids[start:start+len(a)];start+=len(a)
 else:g=pd.factorize(a.hh)[0]
 keep=a.func.notna() & a.srh.notna()
 if (~keep).any():
  print('Missing raw fields',K[int(label)].loc[a.index[~keep],['HS_EQ3','HS_SRH']].isna().sum().to_dict(),flush=True)
 a=a.loc[keep].copy();g=g[keep.values];data[int(label)-2020]=(label,i,a)
 y=a.y.values;f=a.func.astype(float).values;s=a.srh.ge(4).values.astype(float)
 X=np.column_stack([np.ones(len(a)),y,f,s,np.log1p(a.oop/y),a.oop.eq(0)])
 R=np.column_stack([np.ones(len(a)),(a.age-73)/10,f,s,a.hospital.fillna(False).astype(float),np.log(y/np.median(y)),X[:,4:]])
 sets.append((X,R,a.obs.to_numpy(float),a.access.eq(True).to_numpy(float),a.wt.gt(0).values,g,a.country.values,a.proxy.values))

for i,(X,R,obs,y,alive,g,ct,_) in enumerate(sets):
 a=data[i][2];q,sp=[v.reindex(a.index) for v in extra[i]]
 ok=np.isfinite(q.to_numpy())&(obs>0)
 assert sp[ok].notna().all()
 ff=fold[g] if study=='KHP' else ct
 groups=[]
 for c in np.unique(ct):
  j=np.where(ct==c)[0];groups.append((j,np.unique(g[j],return_inverse=True)[1]))
 D.append((X,R,ok,y,alive,g,groups,ff,np.column_stack([q.gt(.1),q.gt(.25),sp.eq(True)]).astype(bool)))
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
 freq=np.bincount(rng.integers(N,size=N),minlength=N) if seed else np.ones(N)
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
 np.save("KHP_coverage.npy",pool.map(run,[(i,j) for i in range(5 if study=="SHARE" else 1) for j in range(B+1)]))
