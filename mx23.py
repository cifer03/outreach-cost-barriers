from pathlib import Path
import pandas as pd,numpy as np,zipfile,io,glob,sys
from scipy.special import expit,logit
from scipy.stats import t
data=[];extra=[];flow=[];D=[];N=1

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

def score(x,y,w,z):
 if y.nunique()<2:return np.full(len(z),np.nan)
 sc=StandardScaler().fit(x)
 model=LogisticRegression(C=1,max_iter=1000).fit(sc.transform(x),y,sample_weight=w/w.mean())
 return model.predict_proba(sc.transform(z))[:,1]
master=read('master_follow_up_file_2024.dta')
rows=[]
a=wave(12)
for yr,n0,n1 in [(12,4095,3059),(15,5423,3591),(18,4723,3266)]:
 b=wave(yr+3)
 sel=a.direct&a.age.between(60,120)&a.bar.eq(0)&a.inc.gt(0)&a.factori.gt(0)&a.oop.notna()&a.adl.notna()&a.poor.notna()
 x=a[sel].copy();f=b.reindex(x.index)
 o=f.bar.notna()&f.oop.notna()&f.inc.gt(0)
 assert len(x)==n0 and o.sum()==n1
 x['rank']=x.inc.rank(pct=True);x['log']=np.log1p(x.oop/(12*x.inc));x['zero']=x.oop.eq(0).astype(int)
 cols=['age','rank','poor','adl','log','zero']
 p=score(x[cols],o.astype(int),x.factori,x[cols])
 w=x.factori/np.maximum(p,.01);w=w[o].clip(upper=w[o].quantile(.99))
 for col in cols:
  z=x[col].astype(float);m=np.average(z,weights=x.factori);sd=np.average((z-m)**2,weights=x.factori)**.5
  rows.append([2000+yr,col,(np.average(z[o],weights=x.factori[o])-m)/sd,(np.average(z[o],weights=w)-m)/sd,w.sum()**2/(w@w)])
 a=b
pd.DataFrame(rows,columns='start variable before after ESS'.split()).to_csv('mxbal.csv',index=False)
