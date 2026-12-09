"""US S3 vs S2 yield, 2018–20. Run in a fresh private directory with licensed archives."""
import os
from multiprocessing import get_context

from pathlib import Path
import pandas as pd,numpy as np,zipfile,io,glob,sys
from scipy.special import expit,logit
from scipy.stats import t
data=[];extra=[];flow=[];D=[];N=1
study="HRS"

"""Independent specification for auditing archived model counts. Run from project root."""
from pathlib import Path
import zipfile,io
import pandas as pd
import numpy as np
out=Path('review')
def month(y,m):
 y=pd.to_numeric(y,errors='coerce');m=pd.to_numeric(m,errors='coerce')
 return (y*12+m).where(y.between(1990,2030)&m.between(1,12))
def usa():
 Path("review").mkdir(exist_ok=True)
 z=zipfile.ZipFile('randhrs1992_2022v2_STATA.zip');path=Path('review/randhrs1992_2022v2.dta')
 if not path.exists():z.extract(path.name,path.parent)
 r=pd.io.stata.StataReader(path);fields=r.variable_labels();adl=['dressa','batha','eata','beda','toilta']
 cols=['hhidpn','hhid','rasex']+[f'{p}{w}{k}' for w in [14,15] for p,ks in [('r',adl+['agey_e','wtresp','iwendy','iwendm','liwrefm','oopmdo']),('h',['hhres','hhid','itot'])] for k in ks if f'{p}{w}{k}' in fields]
 raw=pd.concat(pd.read_stata(path,columns=cols,chunksize=800,convert_categoricals=False)).set_index('hhidpn');waves={}
 for w in [14,15]:
  def get(p,k):return raw[f'{p}{w}{k}']
  q=pd.DataFrame(dict(cluster=raw.hhid,hh=get('h','hhid'),age=get('r','agey_e'),wt=get('r','wtresp'),inc=get('h','itot'),size=get('h','hhres'),female=raw.rasex.eq(2)))
  q['date']=month(get('r','iwendy'),get('r','iwendm'));items=raw[[f'r{w}{k}' for k in adl]]
  q['adl']=items.eq(1).any(axis=1).where(items.isin([0,1]).all(axis=1))
  if w>=10:
   ref=get('r','liwrefm').where(get('r','liwrefm').gt(0));exp=get('r','oopmdo')
   q['expense']=12*exp.where(exp.ge(0))/ref;q['start']=q.date-ref
  waves[w]=q
 return waves,range(8,15)
def coverage(q):
 g=q.groupby('hh');return q['size'].eq(g['size'].transform('size'))&q['size'].eq(g['size'].transform('min'))&q['size'].eq(g['size'].transform('max'))&q.inc.eq(g.inc.transform('max'))&q.inc.eq(g.inc.transform('min'))
waves=usa()[0]
path='review/randhrs1992_2022v2.dta'
h=pd.concat(pd.read_stata(path,columns=['hhidpn']+[f'r{w}{k}' for w in [14,15] for k in ['shlt','hosp']],chunksize=1000,convert_categoricals=False)).set_index('hhidpn')
for w,p in [(14,'Q'),(15,'R')]:
 z=zipfile.ZipFile(f'h{2*w-10}sta.zip')
 a=pd.read_stata(io.BytesIO(z.read(next(n for n in z.namelist() if n.lower().endswith('n_r.dta')))),convert_categoricals=False)
 a.columns=a.columns.str.upper()
 a.index=a.HHID.astype(int)*1000+a.PN.astype(int)
 assert a.index.is_unique
 b=waves[w]
 for name,k in [('med','188'),('cost','290')]:
  if p+'N'+k in a:
   v=pd.to_numeric(a[p+'N'+k],errors='coerce')
   b[name]=v.eq(1).where(v.isin([1,5]))
 b['srh']=h[f'r{w}shlt']
 b['hospital']=h[f'r{w}hosp']
 g=b.groupby('hh')
 b['ratio']=(g.expense.transform('sum')/b.inc).where(coverage(b)&b.inc.gt(0)&b['size'].eq(g.expense.transform('count')))

d=waves[14]
d=d[d.age.between(60,120)&d.cost.eq(False)&d.ratio.notna()&d.srh.between(1,5)&d.adl.notna()&d.hospital.isin([0,1])&d.cluster.notna()].copy()
d["out"]=waves[15].cost
d["next_ratio"]=waves[15].ratio

v=waves[15];valid=v.ratio.notna()&v.wt.gt(0)
net=(v.inc*(1-v.ratio)/v['size']/365)[valid].sort_values()
wt=v.wt.reindex(net.index);median=net.iloc[wt.cumsum().searchsorted(wt.sum()/2)]
conv=258.811/245.120
line=max(2.15*conv,1.15*conv+.5*median)
daily=(v.inc/v['size']/365).reindex(d.index)
print('US reference respondents',len(net),'Daily threshold',line)
g,units=pd.factorize(d.cluster);N=len(units);ff=np.random.default_rng(71).permutation(N)[g]%5
inc=(d.inc/d['size']).values
X=np.column_stack([np.ones(len(d)),inc,d.adl.astype(float),d.srh.ge(4),np.log1p(d.ratio),d.ratio.eq(0)])
R=np.column_stack([X[:,[0,2,3,4,5]],np.log(inc/np.median(inc)),(d.age-70)/10,d.female,d.hospital]).astype(float)
ok=(d.out.notna()&d.next_ratio.notna()).to_numpy();y=d.out.eq(True).to_numpy(float)
assert np.isfinite(R).all() and np.isfinite(X).all() and g.min()>=0

assert len(d)==7214 and ok.sum()==5402 and np.isfinite(daily[ok]).all()
b=np.column_stack([d.next_ratio>.10,d.next_ratio>.25,(d.next_ratio>0)&(d.next_ratio*daily>.4*(daily-line))])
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
   a=sel[[4,0],1,:]
   np.testing.assert_allclose(a@u,np.ceil(.2*u.sum()))
   denom=a@w
   if min(denom)<=0: raise ValueError('No observed places')
   rates=1000*(a@ev[:2].T)/denom[:,None]
   cov=100*(sel@ev.T)/np.where(ev.sum(1)>0,ev.sum(1),np.nan)
   return rates,cov
if __name__=='__main__':
 with get_context('fork').Pool(int(os.getenv('WORKERS',2))) as pool:
  result=pool.map(run,[(0,i) for i in range(2001)])
 rates,cov=map(np.array,zip(*result))
 np.save('yield_check.npy',cov)
 delta=rates[:,1]-rates[:,0]
 assert np.isfinite(rates).all()
 ci=np.percentile(delta[1:],[2.5,97.5],axis=0)
 tab=pd.DataFrame(dict(outcome=['High spending','Cost barrier'],S2=rates[0,0],S3=rates[0,1],difference=delta[0],lower=ci[0],upper=ci[1],median=np.median(delta[1:],axis=0)))
 print(tab.to_string(index=False))
 tab.to_csv('HRS_yield85.csv',index=False)
 np.save('yield_draws.npy',rates)
