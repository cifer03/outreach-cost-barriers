"""Eligibility, characteristics, unknown outcomes, balance and missing-outcome sensitivity."""
from pathlib import Path
import sys,numpy as np,pandas as pd
from scipy.special import expit
from supplement import weights
key=sys.argv[1]
rootdir=Path(__file__).resolve().parent
rows=[];dem=[];statusrows=[];diffs=[];imb=[];scenarios=[]
def stage(k,start,*rules):
 mask=np.ones(len(rules[0]),bool);r=[k,start]
 for rule in rules:
  mask &= np.asarray(rule,bool);r.append(mask.sum())
 rows.append(r)
def baseline(k,age,sex,lim,bad,zero):
 a=np.array([age,sex,lim,bad,zero],float)
 assert np.isfinite(a).all()
 dem.append([k,len(age),a[0].mean(),a[0].std(ddof=1),sum(a[0]>=80),*a[1:].sum(axis=1)])
 return a
def status_audit(k,u,*masks):
 u=np.asarray(u,bool);r=[k,u.sum()]
 for mask in masks:
  z=np.asarray(mask,bool);r.append((u&z).sum());u=u&~z
 statusrows.append(r+[u.sum()])
if key=='MX':
 src=(rootdir/'mx_eligibility.py').read_text().split('waves={')[0];exec(src)
 waves={y:wave(y) for y in Y}
 for i,w in enumerate(Y[:-1]):
  a=waves[w];j=a.factori.gt(0)&a.adl.notna()&a.poor.notna()
  stage(w,a.tipent.isin([1,2,3,4]).sum(),a.direct,a.age.between(60,120),a.bar.notna(),a.bar.eq(0),a.inc.gt(0),a.oop.notna(),j)
  d=a[a.direct&a.age.between(60,120)&a.bar.eq(0)&a.inc.gt(0)&a.oop.notna()&j]
  f=waves[w+3].reindex(d.index)
  baseline(w,d.age,d.sex.eq(2),d.adl.gt(0),d.poor,d.oop.eq(0))
  status_audit(w,f.bar.isna(),f.tipent.eq(5),f.tipent.isin([3,4]))
else:
 src=(rootdir/(key+'.py')).read_text().split('def run(')[0]
 rawparts={};links={};initial={}
 src=src.replace(" return f[f.ratio.notna()].copy()", " if w==5:initial[5]=f\n return f[f.ratio.notna()].copy()")
 src=src.replace(' h=h[h.H_INC',' rawparts[w]=(a,h);links[w]=load("id")\n h=h[h.H_INC').replace("columns=['hhidpn']+[","columns=['hhidpn','inw14','r15iwstat']+[").replace(' d=a[a.agey',' initial[w]=a.copy()\n d=a[a.agey')
 exec(src)
 key=sys.argv[1]
 if key=='SHARE':
  cv=read(6,'cv_r',['deceased']);hc=read(6,'hc',['hc114_'])
 if key.startswith('CN'):
  stat=read('H_CHARLS_D_Data.zip','H_CHARLS_D_Data',['inw2','r3iwstat'])
 full=[]
 for i,(X,R,ok,y,alive,g,groups,fold,b) in enumerate(D):
  if key=='KHP':
   w=2020+i;a=data[i][2];q,hh=rawparts[w]
   cost=q.AH1_1_D.eq(1).where(q.AH1.eq(1)&q.AH1_1_D.isin([1,2])).mask(q.AH1.isin([2,3]),False)
   stage(w,len(q),q.index.isin(q.index),(w-q.BIRTH_Y).between(60,120),cost.notna(),cost.eq(False),q.HHID.map(hh.H_INC_TOT).gt(0),q.index.isin(K[w].index),q.index.isin(a.index))
   age=a.age;sex=q.SEX.reindex(a.index).eq(2)
   full.append(baseline(w,age,sex,X[:,2],X[:,3],X[:,5]))
   if not i:continue
   v=rawparts[w+1][0];flag=links[w+1].set_index('PIDWON').CH1.reindex(a.index).isin([12,21])|v.DEATH_I_YN.reindex(a.index).eq(1)
   status_audit(w,a.access.isna(),flag,a.index.isin(v.index))
  if key=='SHARE':
   a=data[i][2];q=initial[5].xs(i+1,level=1);age=a.age;sex=q.gender.reindex(a.index).eq(2)
   stage(i,len(q),q.country.isin(a.country.unique()),q.age_int.between(60,120),q.cost.notna(),q.cost.eq(False),q.thinc.gt(0),q.ratio.notna(),q.index.isin(a.index))
   status_audit(i,a.access.isna(),a.index.isin(dead),a.index.isin(hc.index),a.index.isin(cv.index))
  if key=='HRS':
   q=waves[14];age=d.age;sex=d.female
   stage(i,h.inw14.sum(),h.inw14.eq(1),q.age.between(60,120),q.cost.notna(),q.cost.eq(False),q.inc.gt(0),q.ratio.notna(),q.index.isin(d.index))
   t=h.r15iwstat.reindex(d.index);live=~t.isin([5,6]).values
   status_audit(i,d.out.isna(),~live,t.eq(4))
  if key.startswith('CN'):
   a=initial[2];age=d.agey;sex=d.ragender.eq(2)
   stage(i,stat.inw2.sum(),a.index.isin(stat[stat.inw2.eq(1)].index),a.agey.between(60,120),a.cost.notna(),a.cost.eq(False),a.inc.gt(0),a.expanded.notna(),a.index.isin(d.index))
   t=stat.r3iwstat.reindex(d.index);status_audit(i,d.out.isna(),t.isin([5,6]),t.eq(4),t.eq(9))
  if key!='KHP':baseline(i,age,sex,X[:,2],X[:,3],X[:,5])
  z=np.load('new'+key+str(i)+'.npz');p,wt,r=[z[k] for k in ('p','w','r')]
  assert np.array_equal(wt>0,ok)
  vals=[]
  for u in [np.array(age),X[:,3],pd.Series(X[:,1]).rank(pct=True).values]:
   vals.extend([u[ok].mean(),u[~ok].mean(),(u[ok].mean()-u[~ok].mean())/np.sqrt((u[ok].var(ddof=1)+u[~ok].var(ddof=1))/2)])
  diffs.append([i,*vals])
  for label,u in zip(['age','rank','function','poor','log','zero'],[np.array(age),r,*X[:,2:].T]):
   v=u[alive.astype(bool)]
   imb.append([i,label,(u[ok].mean()-v.mean())/v.std(),(np.average(u,weights=wt)-v.mean())/v.std()])
  if key not in ('KHP','HRS'):continue
  if key=='KHP':known=a.obs.to_numpy(bool);fin=extra[i][0].reindex(a.index).notna().values;live=np.ones(len(a))
  else:known=d.out.notna().values;fin=d.next_ratio.notna().values
  pa=R@fit(R,y,known.astype(float));ph=R@fit(R,b[:,0].astype(float),fin.astype(float))
  for cap in [.1,.2,.3]:
   n=int(np.ceil(cap*len(y)));cut=np.partition(p,-n,axis=1)[:,[-n]];above=p>cut;tied=p==cut
   m=above+tied*((n-above.sum(1))/tied.sum(1))[:,None];da=m[1]-m[0];dh=m[3]-m[2];ans=[]
   for k in [1,2,4,8,32,64]:
    yy=live*np.where(known,y,expit(pa+np.log(k)*np.sign(da)));bb=live*np.where(fin,b[:,0],expit(ph-np.log(k)*np.sign(dh)))
    ans.append(100*(dh@bb/bb.sum()-da@yy/yy.sum()))
   scenarios.append([i,cap,*ans])
 if key=='KHP':baseline('validation',*np.concatenate(full[1:],axis=1))
for tag,values in [('flow',rows),('demo',dem),('unknown',statusrows),('balance',imb),('smd',diffs),('missing',scenarios)]:
 if values:pd.DataFrame(values).to_csv('audit_'+key+'_'+tag+'.csv',index=False)
