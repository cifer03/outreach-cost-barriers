import pandas as pd,numpy as np,glob
from scenarios import L
def label(k,i):
 return L[5+int(i)] if k=='MX' else L[['HRS','KHP','SHARE','CNperson','CNhh'].index(k)]
p=pd.read_csv('out/paired.csv')
p['sample']=[label(k,i) for k,i in zip(p.key,p.period)]
p=p.groupby(['sample','draw']).mean(numeric_only=True).drop(columns=['imp','period'])
s=pd.read_csv('out/scenarios.csv')
a=s.pivot(index=['sample','capacity'],columns='rule',values='zero_share')[['35','45','36','46']]
a=a.reindex(pd.MultiIndex.from_product([L,[10,20,30]],names=a.index.names))
def effects(a,m):
 x,y,z,w=[a[m+i] for i in ['35','45','36','46']]
 a['barrier_contribution']=(y-x+w-z)/2
 a['high_contribution']=(z-x+w-y)/2
 a['total']=w-x
 a['high_minus_barrier']=z-y
 assert np.allclose(a.total,a.high_contribution+a.barrier_contribution)
effects(a,'');effects(p,'zero')
a.to_csv('out/pathways.csv')
print((a.high_minus_barrier<0).sum())
for j in ['std','spl']:
 p[j+'addPay']=p[j+'Extended']-p[j+'Base']
 p[j+'addIncome']=p[j+'Base']-p[j+'Health']
p['deltaPay']=p.spladdPay-p.stdaddPay
p['deltaIncome']=p.spladdIncome-p.stdaddIncome
q=p.xs(0,level=1).reindex(L)
s20=s[s.capacity==20].set_index(['sample','rule'])
for rule in ['35','45','36','46']:
 for var,col in zip(['zero','bar','high'],['zero_share','barrier_cov','high_cov']):
  err=abs(q[var+rule]-s20.xs(rule,level=1)[col]).max()
  print(rule,var,err)
r=p.drop(0,level=1).groupby(level=0)
assert (r.size()==2000).all()
d=pd.concat([q.stack(),r.quantile(.025).stack(),r.quantile(.975).stack(),r.mean().stack()],axis=1)
d.columns=['estimate','p025','p975','mean_refit'];d.index.names=['sample','metric'];d.to_csv('out/diagnostics.csv')
print(d.loc[(slice(None),['deltaPay','deltaIncome','high_minus_barrier']),:].round(2))
f=pd.concat([pd.read_csv(t) for t in sorted(glob.glob('out/refit_*.csv'))])
f['sample']=[label(k,i) for k,i in zip(f.study,f.part)]
f=f.groupby(['sample','group','draw']).mean(numeric_only=True).drop(columns='part')
f['recovery']=f.freeze_zero-f.S4
f['alone_loss']=100-f.vary_zero
u=f.groupby(level=[0,1]).mean()
u.to_csv('out/stability.csv')
print(u.xs('zh',level=1).round(2).to_string())
t=pd.read_csv('out/reclass_parts.csv')
v=t.groupby(['sample','class'])['n'].sum().to_frame()
for col in ['bottom20','past_high','past_zero']:
 v[col]=(t[col]*t.n).groupby([t['sample'],t['class']]).sum()/v.n
v.to_csv('out/reclass.csv');print(v.round(2))
print(s20.xs('BH50',level=1).round(2).to_string())
print(q.iloc[:2,12:].round(2).T)
from scenarios import M
z=[]
for l in L:
 for h in M[l]:
  x=np.load('new'+h+'.npz');w=x['w'];b=x['b']>0;y=x['y']>0
  high=x['p'][4]>(.1 if l.startswith('Mexico') else np.log1p(.1))
  for code,m in [('barrier',y),('high',b),('barrier_only',y&~b),('high_only',b&~y),('both',b&y)]:
   if w[m].sum():z.append([l,h,code,(m&(w>0)).sum(),100*np.average(high[m],weights=w[m]),100*np.average(x['p'][4,m]==0,weights=w[m])])
z=pd.DataFrame(z,columns=['sample','part','outcome','records','prior_high','prior_zero'])
z.to_csv('out/history_parts.csv',index=False)
z.groupby(['sample','outcome']).mean(numeric_only=True).to_csv('out/history.csv')
print(z.groupby(['sample','outcome']).prior_high.mean().unstack().round(1))
