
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
def select(s,k):
 t=np.sort(s)[-k];return (s>t)*1.+(s==t)*((k-(s>t).sum())/(s==t).sum())
policy=[];gap=[];ci=[]
def evaluate(a,b,y,den,mode):
 ok=a.direct&a.age.between(60,120)&a.bar.eq(0)&a[den].gt(0)&a.factori.gt(0)&a.oop.notna()&a.adl.notna()&a.poor.notna()
 if mode.startswith('common'):
  ok &= a.inc.gt(0)&a.unit.gt(0)
 if mode=='noimp':ok &= a.clean
 x=a.loc[ok].copy();f=b.loc[ok]
 x['ratio']=x.oop/(12*x[den]);x['zero']=x.oop.eq(0).astype(int);x['log']=np.log1p(x.ratio)
 x['rank']=x[den].rank(pct=True);x['bar']=f.bar;x['med']=f.med
 x['bur']=(f.oop/(12*f[den])).where(f[den].gt(0))
 x['fold']=[int(hashlib.sha256(str(i).encode()).hexdigest(),16)%5 for i in x.index.get_level_values(0)]
 obs=x.bar.notna()
 if y!=21:obs &= x.bur.notna()
 if mode.startswith('common') and y!=21:obs &= f.inc.gt(0)&f.unit.gt(0)
 if mode=='noimp':obs &= f.clean
 if mode=='restricted':obs0=x.ratio.le(.1);x=x[obs0];obs=obs[obs0];f=f[obs0]
 x["rank"]=x[den].rank(pct=True)
 tag=dict(window=f'20{y}-20{y+3}',denominator=den,analysis=mode)
 flow.append(dict(**tag,baseline=len(x),next_of_kin=f.tipent.eq(5).sum(),proxy=f.tipent.isin([3,4]).sum(),bar_known=x.bar.count(),paired=obs.sum(),zero=x.zero.sum()))
 if obs.sum()<30:return None
 cols=['age','rank','poor','adl','log','zero']
 risk=~f.tipent.eq(5) if mode=='exclude_NOK' else pd.Series(True,index=x.index)
 assert not (obs&~risk).any()
 p=score(x.loc[risk,cols],obs[risk].astype(int),x.factori[risk],x[cols])
 x['w']=x.factori/np.maximum(p,.01);x['observed']=obs;x.w=x.w.clip(upper=x.loc[obs,'w'].quantile(.99)).where(obs,0)
 for g,u in x[obs].groupby('zero'):
  for out in ['bar','med','bur']:
   t=u.dropna(subset=[out]);ev=t[out].gt(.1 if out=='bur' else 0)
   if len(t):rates.append(dict(**tag,zero=g,outcome=out,n=len(t),events=ev.sum(),weighted_rate=np.average(ev,weights=t.w)))
 return x
def compare(train,test,y,den,mode,cut):
 base=['rank','adl','poor'];full=base+['log','zero']
 scores={'S1':-test['rank'].values,'S2':test.ratio.values}
 for label,cols,target in [('S3',base,'bar'),('S4',full,'bar'),('S5',base,'bur'),('S6',full,'bur'),('simple',['rank','poor'],'bar')]:
  pred=np.full(len(test),np.nan)
  for h in range(5):
   tr=train[(train.fold!=h)&train.observed];ix=test.fold.eq(h)
   if ix.any() and len(tr):pred[ix]=score(tr[cols],tr[target].gt(cut if target=='bur' else 0).astype(int),tr.w,test.loc[ix,cols])
  scores[label]=pred
 for i,j,k in [('S7','S3','S5'),('S8','S4','S6')]:scores[i]=(pd.Series(scores[j]).rank(pct=True)+pd.Series(scores[k]).rank(pct=True)).values/2
 if not all(np.isfinite(v).all() for v in scores.values()):raise ValueError('Insufficient training events '+str((den,mode,cut)))
 for cap in [.1,.2,.3]:
  tag=dict(window=f'20{y}-20{y+3}',denominator=den,analysis=mode,threshold=cut,capacity=cap)
  k=int(np.ceil(cap*len(test)));sel={i:select(s,k) for i,s in scores.items()}

  assert all(abs(z.sum()-k)<1e-5 for z in sel.values())
  cl=pd.factorize(test.index.get_level_values(0))[0]
  rng=np.random.default_rng(20261208+y)
  draws=rng.exponential(size=(1000,cl.max()+1))
  def gain(event,L,H):
   idx=(event&test.observed).to_numpy()
   w=test.w.to_numpy()[idx];dif=(sel[L]-sel[H])[idx]
   ww=draws[:,cl[idx]]*w
   return 100*(w@dif)/w.sum(),100*(ww@dif)/ww.sum(axis=1)
  h,H=gain(test.bur.gt(cut),'S6','S5')
  b,B=gain(test.bar.eq(1),'S4','S3')
  value=h-b;boot=H-B
  if mode=='original':ref[y,cap]=(value,boot)
  v,z=ref[y,cap]
  rows.append([y,mode,cap,k,h,b,value,*np.percentile(boot,[2.5,97.5]),value-v,*np.percentile(boot-z,[2.5,97.5])])
def run30(waves):
 for mode in ['original','exclude_NOK']:
  for y in [12,15,18]:
   x=evaluate(waves[y],waves[y+3],y,'inc',mode)
   if y==12:train=x
   compare(train,x,y,'inc',mode,.1)
 return pd.DataFrame(rows,columns='start scenario capacity slots high_gain barrier_gain gap low high delta delta_low delta_high'.split())
ref={};rows=[]
master=read('master_follow_up_file_2024.dta')
out=run30({y:wave(y) for y in [12,15,18,21]})
f=pd.DataFrame(flow)
assert np.isfinite(out.drop(columns='scenario')).all().all()
out.to_csv('mx30.csv',index=False);f.to_csv('mxflow.csv',index=False)
