
from pathlib import Path
import numpy as np,pandas as pd,zipfile,hashlib,sys
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
R=Path('raw73')
Y=[12,15,18,21,24]
files={}; checks=[];flow=[];rates=[];perf=[];over=[]
for p in R.rglob('*.[dD][tT][aA]'):
 files.setdefault(p.name.lower(),[]).append(p)
def read(name):
 paths=files.get(name.lower(),[])
 if len(paths)!=1:raise RuntimeError('Need exactly one extracted '+name+' found '+str(len(paths)))
 t=pd.read_stata(paths[0],convert_categoricals=False,preserve_dtypes=False)
 keys=['cunicah','np']
 for k in keys:
  names=[c for c in t if c.lower()==k]
  if not names:raise ValueError(name+' missing '+k)
  values=[]
  for col in names:
   a=t[col].astype(str).str.strip().str.replace(r'\.0+$','',regex=True)
   if not a.str.fullmatch('[0-9]+').all():raise ValueError(name+' invalid key '+col)
   values.append(a.astype('int64'))
  if any(not values[0].equals(v) for v in values[1:]):raise ValueError(name+' conflicting key '+k)
  t=t.drop(columns=names)
  t[k]=values[0]
 if t.duplicated(keys).any():raise ValueError(name+' duplicate person keys')
 t.columns=t.columns.str.lower()
 t=t.loc[:,~t.columns.isin(['unhhid','unhhidnp'])]
 if t.columns.has_duplicates:raise ValueError(name+' duplicate columns '+str(t.columns[t.columns.duplicated()].tolist()))
 print('Checked:',name,flush=True)
 return t.set_index(keys)
def num(x):return pd.to_numeric(x,errors='coerce')
def binary(a):return num(a).where(num(a).isin([1,2])).rsub(2)
def wave(y):
 suf='_'+str(y)
 def sub(t):return t.filter(regex=suf+'$').rename(columns=lambda c:c[:-3]).apply(num)
 name={12:'sect_a_c_d_e_pc_f_h_i_em',18:'sect_a_c_d_f_e_pc_h_i'}.get(y,'sect_a_c_d_e_pc_f_h_i')
 c=sub(read(f'{name}_20{y}.dta'));d=sub(read(f'sect_d_imputed_20{y}.dta'))
 m=sub(master)[['age','sex','tipent','factori','subhog']]
 a=m.join(c[['c1','d15','d16c','d12c','h13','h16a','h17a','h18a','h19a']])
 a['inc']=np.nan
 if y!=24:
  i=sub(read(f'income_20{y}.dta'))
  a['inc']=i.income
  a['unit']=a.inc.groupby([a.index.get_level_values(0),a.subhog]).transform('sum',min_count=1)
  a.loc[~a.tipent.isin([1,2,3,4])|a.inc.isna(),'unit']=np.nan
 else:a['unit']=np.nan
 items=['d6']+['d9_'+str(i+int(y<18)) for i in [1,2,3]]+['d12a']
 v=d[['imam'+k for k in items]].copy()
 v=v.where(v.ge(0)&~v.isin([777777,888888,999999]))
 a['oop']=v.mul([1,1,1,1,12],axis=1).sum(axis=1,min_count=5)
 flags=d[[(k+'_imp' if y<21 else 'dum'+k) for k in items]]
 a['clean']=flags.eq(0).all(axis=1).reindex(a.index,fill_value=False)
 a['bar']=binary(a.d16c).where(a.d15.eq(1)).mask(a.d15.eq(2)&~a.d16c.eq(1),0)
 a['med']=binary(a.d12c)
 a['adl']=a[['h13','h16a','h17a','h18a','h19a']].apply(lambda x:x.map({1:1,2:0,6:1})).sum(axis=1,min_count=5)
 a['poor']=a.c1.ge(4).astype(float).where(a.c1.between(1,5))
 a['direct']=a.tipent.isin([1,2])
 a.loc[~a.direct,['bar','med']]=np.nan
 checks.append(dict(year=2000+y,core=len(c),core_outside_master=len(c.index.difference(m.index)),core_no_cost_key=len(c.index.difference(d.index)),direct=a.direct.sum(),age_invalid=(a.direct&~a.age.between(0,120)).sum(),cost_known=a.loc[a.direct,'oop'].count(),zero=(a.direct&a.oop.eq(0)).sum(),income_known=a.loc[a.direct,'inc'].count(),income_nonpositive=(a.direct&a.inc.le(0)).sum(),flag_codes=','.join(map(str,np.unique(flags.to_numpy().ravel())))))
 return a
from scipy.special import expit
from scipy.stats import norm
import zipfile
def fit(X,y,w):
 b=np.zeros(X.shape[1]);P=np.eye(len(b));P[0,0]=0
 for _ in range(80):
  p=expit(X@b)
  d=np.linalg.solve(X.T@(X*(w*p*(1-p))[:,None])+P,X.T@(w*(y-p))-P@b)
  b+=d/max(1,abs(d).max()/3)
  if abs(d).max()<1e-7:return b
 raise ValueError('Model convergence failed')
def calc(a):
 z=a.inc.eq(0).to_numpy();pos=a.inc.gt(0).to_numpy();ok=z|pos
 o=a.follow.notna().to_numpy();y=a.follow.fillna(0).to_numpy()
 X=np.column_stack([np.ones(len(a)),(a.age-70)/10,a.adl,a.poor,z,a.inc.lt(0),a.inc.isna(),np.log1p(a.inc.fillna(0).clip(lower=0))])
 v=np.ones(len(a)) if o.all() else 1/np.maximum(.01,expit(X@fit(X,o,np.ones(len(a)))))
 v=np.minimum(v,np.quantile(v[o],.99))*o
 def rate(s):return 1000*((s*v)@y)/(s@v)

 s=(6*a.poor+a.adl).to_numpy()
 def alloc(g,n):
  t=np.sort(s[g])[-int(np.ceil(n))]
  return g*((s>t)+1.*(s==t)*(n-(g&(s>t)).sum())/(g&(s==t)).sum())
 out=[]
 for c in (10,20,30):
  k=(int(pos.sum())*c+99)//100
  m=k*z.sum()/ok.sum()
  A,B,C=alloc(pos,k),alloc(z,m)+alloc(pos,k-m),alloc(ok,k)
  for l in [A,B,C]:
   assert abs(l.sum()-k)<1e-6 and np.all((l>=0)&(l<=1))
  r,t,u=map(rate,[A,B,C])
  out.append([k,B@z,C@z,r,t,u,t-r,u-r,t-u])
 return np.array(out)
def run(a,w,B=3000):
 g=pd.factorize(a.index.get_level_values(0))[0];n=g.max()+1
 for ix in [a.inc.eq(0),a.inc.gt(0)]:
  if min((a.follow[ix]==i).sum() for i in [0,1])<10:raise ValueError('Small cell')
 rng=np.random.default_rng(3801);point=calc(a);draw=[]
 for i in range(B):
  count=np.bincount(rng.integers(n,size=n),minlength=n)
  draw.append(calc(a.iloc[np.repeat(np.arange(len(g)),count[g])]))
  if i%200==199:print(w,i+1,flush=True)
 assert np.isfinite(draw).all() and np.isfinite(point).all()

 draw=np.array(draw)
 rows=[]
 for i,c in enumerate([10,20,30]):
  for j,label in enumerate(['B-A','C-A','B-C'],6):
   def add(kind,d,v):
    se=v.std(ddof=1)
    lo,hi=np.quantile(v,[.025,.975])
    rows.append(dict(window=w,capacity=c,contrast=label,test=kind,estimate=d,se=se,lo=lo,hi=hi,p=2*norm.sf(abs(d)/se) if se>0 else 1.,reps=B))
   add('yield',point[i,j],draw[:,i,j])
   if i!=1:add('change_vs_20',point[i,j]-point[1,j],draw[:,i,j]-draw[:,1,j])
 t=pd.DataFrame(point[:,:6],columns=['slots','B_zero_slots','C_zero_slots','A_rate','B_rate','C_rate'])
 t['window']=w;t['capacity']=[10,20,30]
 return pd.DataFrame(rows),t
master=read('master_follow_up_file_2024.dta')
waves={y:wave(y) for y in Y}
res=[]
for y in Y[:-1]:
 a=waves[y];f=waves[y+3]
 j=a.direct&a.age.between(60,120)&a.bar.eq(0)&a.adl.notna()&a.poor.notna()&a.factori.gt(0)
 res.append(run(a.loc[j].assign(follow=f.bar),f'20{y}-20{y+3}'))

def holm(p):
 v=np.asarray(p);order=np.argsort(v);n=len(v)
 return np.minimum(1,np.maximum.accumulate(v[order]*np.arange(n,0,-1)))[np.argsort(order)]
t=pd.concat([r[0] for r in res],ignore_index=True)
a=pd.concat([r[1] for r in res],ignore_index=True)
y=t.test.eq('yield');m=y&t.capacity.eq(20)
for name,mask,n in [('holm8',m&t.contrast.ne('B-C'),8),('holm4',m&t.contrast.eq('B-C'),4),('holm36',y,36),('holm24',~y,24),('holm60',t.p.notna(),60)]:
 assert mask.sum()==n
 t.loc[mask,name]=holm(t.loc[mask,'p'])
assert len(a)==12 and len(t)==60
t.to_csv('MX_tests.csv',index=False)
a.to_csv('MX_allocation.csv',index=False)
