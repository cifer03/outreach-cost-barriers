"""US fixed and moving poverty lines, preserving the archived AVX2 ordering of ties.

The original sampler numbered additional reference families after sorting net
income. NumPy quicksort can order ties differently on AVX-512. Select the AVX2
path before importing numpy, and check the resulting family order explicitly.
"""
import os,sys,hashlib
if __name__=='__main__' and 'AVX512F' not in os.environ.get('NPY_DISABLE_CPU_FEATURES',''):
    os.environ['NPY_DISABLE_CPU_FEATURES']='AVX512F'
    os.execv(sys.executable,[sys.executable,*sys.argv])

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
def run(arg,freq):
 idx,seed=arg;rng=np.random.default_rng(seed);past=[];out=[]
 for i in (range(4) if study=="KHP" else [idx]):
  X,R,ok,y,alive,g,groups,ff,b=D[i];n=len(y);m=np.ones(n)
  for j,h in groups:
   if True:m[j]=freq[joint[i][j]]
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
    for l in range(8):
     end=4+2*(l%2);target=yy if l<2 else bb[:,l//2-1]
     pred[l,te]=x[te,:end]@fit(xx[tr,:end],target[tr].astype(float),ww[tr])
   sel=np.empty((8,3,n))
   for j,h in groups:
    for l in range(8):
     _,ix=np.unique(-pred[l,j],return_inverse=True);c=np.bincount(ix,weights=u[j])
     sel[l][:,j]=np.clip((np.ceil(u[j].sum()*np.array([.1,.2,.3]))[:,None]-(c.cumsum()-c))/np.maximum(1,c),0,1)[:,ix]
   assert np.allclose(sel@u,(sel@u)[0])
   gains=[]
   for l,event in enumerate([y,*b.T]):
    v=w*event
    assert v.sum()>0
    gains.append(100*((sel[2*l+1]-sel[2*l])@v)/v.sum())
   out.append(np.array(gains[1:])-gains[0])
 return np.mean(out,axis=0)


assert len(net)==8729 and abs(line-49.05121871814532)<1e-6
ids0=pd.concat([d.cluster,v.cluster.reindex(net.index)])
assert ids0.notna().all()
cc,uu=pd.factorize(ids0);U=len(uu);joint=[cc[:len(d)]]
print("Reference mapping checksum",hashlib.sha256(cc.astype("<i8").tobytes()).hexdigest(),flush=True)
if hashlib.sha256(cc.astype("<i8").tobytes()).hexdigest() != "7636bd9d9fad547ab9ad36c1c02f4e8677c5c7bf57a5429686e9f34ccd93f903":
 raise RuntimeError("HRS reference-family order differs. Check the RAND release and use NumPy 2.3.5 with AVX2 enabled and AVX512F disabled.")
specs=[(net.to_numpy(float),wt.to_numpy(float),cc[len(d):],conv,daily.to_numpy(float),(daily*d.next_ratio).to_numpy(float))]
years=[2020]
def threshold(spec,freq):
 vals,weights,cluster,conversion,amount,payment=spec
 w=weights*freq[cluster]
 assert w.sum()>0
 mid=vals[np.searchsorted(w.cumsum(),w.sum()/2)]
 return max(2.15*conversion,1.15*conversion+.5*mid)
base=np.array([threshold(s,np.ones(U)) for s in specs])
def simulate(seed,change):
 rng=np.random.default_rng(seed)
 freq=np.bincount(rng.integers(U,size=U),minlength=U) if seed else np.ones(U)
 lines=np.array([threshold(s,freq) for s in specs]) if change else base
 for i,(spec,line0) in enumerate(zip(specs,lines)):
  amount,payment=spec[-2:]
  flag=(payment>0)&(payment>.4*(amount-line0))
  if seed==0:assert np.array_equal(D[i][-1][D[i][2],2],flag[D[i][2]])
  D[i][-1][:,2]=flag
 return run((0,seed),freq),lines
point=simulate(0,True)[0]
print('Reference points verified',point[:,1],flush=True)
def both(seed):
 fixed,_=simulate(seed,False);moving,ln=simulate(seed,True)
 assert np.allclose(fixed[:2],moving[:2])
 return [fixed,moving],ln
from multiprocessing import get_context
with get_context('fork').Pool(3) as pool:arr,lines=zip(*pool.map(both,range(1,1001)))
arr=np.array(arr);assert np.isfinite(arr).all()
rows=[]
for mode,label in enumerate(['fixed','reestimated']):
 for k,tag in enumerate(['minus10','minus25','SPL']):
  for j,cap in enumerate([10,20,30]):
   v=arr[:,mode,2,j].copy();est=point[2,j]
   if k!=2:v-=arr[:,mode,k,j];est-=point[k,j]
   rows.append([label,tag,cap,est,v.std(ddof=1),*np.percentile(v,[2.5,97.5]),v.mean()])
summary=pd.DataFrame(rows,columns='method contrast capacity estimate se lo hi mean'.split())
a=pd.DataFrame([[year,len(s[0]),U,bl,ln.std(ddof=1),*np.percentile(ln,[2.5,97.5]),np.std(arr[:,1,2,1]-arr[:,0,2,1],ddof=1)] for year,s,bl,ln in zip(years,specs,base,np.array(lines).T)],columns='year reference_rows joint_clusters daily_line se lo hi overall_delta20_sd'.split())
summary.to_csv('HRS19.csv',index=False)
a.to_csv('line_diagnostics.csv',index=False)
