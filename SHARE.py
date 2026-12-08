
from pathlib import Path
import pandas as pd,numpy as np,zipfile,io,glob,sys
from scipy.special import expit,logit
from scipy.stats import t
data=[];extra=[];flow=[];D=[];N=4173
study="SHARE"

def analyse(label,i,d,key):
 a=d.loc[d.cost.eq(False)].copy()
 kr=key=='HHID'
 if False: print(label,a.HS_SRH.value_counts(dropna=False).to_dict(),a.INGUN.value_counts(dropna=False).head().to_dict(),a.function.isna().sum(),flush=True)
 a['age']=int(label)-a.BIRTH_Y if kr else a.age_int
 a['func']=a.function.gt(1).where(a.function.notna()) if kr else a.lim
 a['hospital']=a.INGUN.gt(0).where(a.INGUN.ge(0)) if kr else a.hosp
 a['hh']=a[key]
 data.append((label,i,a['hh age func hospital srh country y oop spl proxy income evt obs wt access'.split()]))
import glob,zipfile,io,pandas as pd,numpy as np
def read(w,mod,cols):
 paths=glob.glob(f'sharew{w}_rel9*stata.zip')
 if len(paths)!=1:raise ValueError(f'Need exactly one SHARE wave {w} release 9 Stata ZIP')
 with zipfile.ZipFile(paths[0]) as z:
  name=next(n for n in z.namelist() if n.endswith('_'+mod+'.dta'))
  return pd.read_stata(io.BytesIO(z.read(name)),columns=['mergeid']+cols,convert_categoricals=False).set_index('mergeid')
def wave(w):
 key='hhid'+str(w)
 cv=read(w,'cv_r',[key,'age_int','hhsize','gender','country'])
 ph=read(w,'ph',['ph049d'+str(k) for k in [1,3,4,5,6]])
 cv['adl']=ph.eq(1).any(axis=1).where(ph.isin([0,1]).all(axis=1))
 cv['count5']=ph.eq(1).sum(axis=1).clip(upper=2)
 h=read(w,'hc',['hc114_']).hc114_
 cv['cost']=h.eq(1).where(h.isin([1,5]))
 cols=[k+('' if w==5 else str(w)) for k in ['inpat','outpa','drugs','nurs']]
 f=read(w,'gv_imputations',['implicat','thinc','chronic','eurod','memory','doctor','exrate','pppk'+str(2003+2*w)]+cols).join(cv).join(read(w,'gv_weights',['cchw_w'+str(w)]))
 f['exp']=f[cols].sum(axis=1).where(f[cols].ge(0).all(axis=1))
 g=f.groupby(['implicat',key])
 ok=f[key].ne('')&f.hhsize.gt(0)&f.hhsize.eq(g.exp.transform('count'))&f.hhsize.eq(g.exp.transform('size'))&f.thinc.gt(0)&g.thinc.transform('min').eq(g.thinc.transform('max'))
 f['ratio']=(g.exp.transform('sum')/f.thinc).where(ok)
 f=f.set_index('implicat',append=True,verify_integrity=True)
 return f[f.ratio.notna()].copy()
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import LeaveOneGroupOut,cross_val_predict
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
def outcome(w):
 if w<8:
  v=read(w,'hc',['hc114_']).hc114_
  return v.eq(1).where(v.isin([1,5]))
 v=read(w,'hc',['hc841d1','hc841d2'])
 return v.eq(1).any(axis=1).where(v.isin([0,1]).all(axis=1))
from sklearn.model_selection import GroupKFold
from scipy.stats import t
def status(w):
 p=read(w,'ph',['ph003_']+['ph049d'+str(i) for i in [1,3,4,5,6]])
 h=read(w,'hc',['hc012_']).hc012_
 ad=p.iloc[:,1:]
 return pd.DataFrame(dict(srh=p.ph003_.where(p.ph003_.between(1,5)),lim=ad.eq(1).any(axis=1).where(ad.isin([0,1]).all(axis=1)),hosp=h.eq(1).where(h.isin([1,5])),access=outcome(w)))

def calc(label,i,d,key,f):
 d=d.copy()
 d['access']=f.access
 d['obs']=d.access.notna()
 keep=d.groupby('country').obs.agg(['sum','mean'])
 d=d[d.country.isin(keep[(keep['sum']>=100)&(keep['mean']>.05)].index)].copy()
 d['dead']=d.index.isin(dead)
 assert not (d.dead & d.obs).any()
 a=d[~d.cost.astype(bool)]
 flow.append([label,i,a.country.nunique(),len(a),a.dead.sum(),a.obs.sum(),(~a.dead&~a.obs).sum(),a.access.eq(True).sum()])
 d['rankinc']=(d.groupby('country').y.rank()-.5)/d.groupby('country').y.transform('size')
 d['g']=2*d.flag.astype(int)+(d.oop>.1*d.y).astype(int)
 d['wt']=0.
 z=d[~d.dead]
 x=np.column_stack([z.age_int,z.age_int**2,z.gender,z.lim,z.hosp,z.cost,pd.get_dummies(z.srh),pd.get_dummies(z.country),z.rankinc,np.log(z.y),pd.get_dummies(z.g)]).astype(float)
 x=StandardScaler().fit_transform(x)
 p=LogisticRegression(max_iter=500).fit(x,z.obs).predict_proba(x)[:,1]
 d.loc[z.index,'wt']=np.minimum(1/p,np.quantile(1/p[z.obs],.99))
 d['evt']=d.access.eq(True)*d.wt
 d['proxy']=(d.oop/(d.y-d.spl)).mask(d.y<=d.spl,np.inf).mask(d.oop.eq(0),0)
 d['income']=-d.y;d['traditional']=d.oop/d.y
 analyse(label,i,d,key)

s={i:status(i) for i in [5,6]}
dead=set(read(6,'cv_r',['deceased']).query('deceased==1').index)
lines=[];frames=wave(5);f=wave(6)
for imp in range(1,6):
 w=5;key='hhid5';b=frames.xs(imp,level=1,drop_level=False)
 if True:
  d=b.droplevel(1).join(s[w])
  d=d[d.country.ne(25)].copy()
  conv=.799*107.20/109.35*d['pppk'+str(2003+2*w)]/d.exrate
  d['y']=d.thinc/d.hhsize/365/conv.where(conv.gt(0))
  d['oop']=d.y*d.ratio;d['net']=d.y-d.oop
  d['wt']=d['cchw_w'+str(w)]
  med={}
  for ct,q in d[d.wt.gt(0)&d.net.notna()].groupby('country'):
   q=q.sort_values('net');med[ct]=q.net.iloc[np.searchsorted(q.wt.cumsum(),q.wt.sum()/2)]
   lines.append([w,imp,ct,q[key].nunique(),med[ct],max(2.15,1.15+.5*med[ct])])
  d['spl']=(1.15+.5*d.country.map(med)).clip(lower=2.15)
  d=d[d.age_int.between(60,120)&d.gender.isin([1,2])].dropna(subset=['cost','srh','lim','hosp','y','spl']).copy()
  d['flag']=(d.oop>0)&(d.oop>.4*(d.y-d.spl))
  d['function']=d.count5
  calc('5-6',imp,d,key,s[6])
  w=6;key='hhid6';d=f.xs(imp,level=1).copy()
  conv=.799*107.20/109.35*d['pppk'+str(2003+2*w)]/d.exrate
  d['y']=d.thinc/d.hhsize/365/conv.where(conv.gt(0))
  d['oop']=d.y*d.ratio;d['net']=d.y-d.oop
  d['wt']=d['cchw_w'+str(w)]
  med={}
  for ct,q in d[d.wt.gt(0)&d.net.notna()].groupby('country'):
   q=q.sort_values('net');med[ct]=q.net.iloc[np.searchsorted(q.wt.cumsum(),q.wt.sum()/2)]
   lines.append([w,imp,ct,q[key].nunique(),med[ct],max(2.15,1.15+.5*med[ct])])
  d['spl']=(1.15+.5*d.country.map(med)).clip(lower=2.15)
  extra.append((d.ratio,(d.oop.gt(0)&d.oop.gt(.4*(d.y-d.spl))).where(d.spl.notna())))
sets=[];start=0
for label,i,a in data:
 kr='-' not in label
 if kr:g=ids[start:start+len(a)];start+=len(a)
 else:g=pd.factorize(a.hh)[0]
 y=a.y.values;f=a.func.astype(float).fillna(0).values;s=a.srh.ge(4).values.astype(float)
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
 np.save("SHARE_coverage.npy",pool.map(run,[(i,j) for i in range(5 if study=="SHARE" else 1) for j in range(B+1)]))

# Table S25. Keep the five imputation-specific denominators separate.
counts = []
for i, (_, _, frame) in enumerate(data):
    paired = D[i][2]
    case = frame.access.eq(True)
    counts.append(pd.DataFrame(dict(country=frame.country, eligible=1,
        known=frame.access.notna(), both=paired, events=case,
        paired_cases=case & paired)).groupby("country").sum())
country_summary = pd.concat(counts).groupby(level=0).mean()
country_summary["both_pct"] = 100 * country_summary.both / country_summary.eligible
country_summary.to_csv("share_countries.csv")
