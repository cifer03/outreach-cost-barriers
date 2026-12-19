import pandas as pd,numpy as np,glob,sys
from scipy.stats import norm,t
from scenarios import L
draft='draft' in sys.argv
def label(k,i):
 return L[5+int(i)] if k=='MX' else L[['HRS','KHP','SHARE','CNperson','CNhh'].index(k)]
p=pd.read_csv('out/paired.csv',on_bad_lines='skip')
last=int(p.draw.max())-1 if draft else 2000
p=p[p.draw<=last].copy()
assert len(p)==14*(last+1)
p['sample']=[label(k,i) for k,i in zip(p.key,p.period)]
p=p.groupby(['sample','imp','draw']).mean(numeric_only=True)
p['path']=p.zero36-p.zero45
p['joint']=p.zero46-p.zero35
p['income']=(p.splBase-p.splHealth)-(p.stdBase-p.stdHealth)
p['payments']=(p.splExtended-p.splBase)-(p.stdExtended-p.stdBase)
p['history']=p.onlyBar-p.onlyHigh
p['places']=p.BHshare-p.zero46
p['barrier']=p.BHbar-p.bar46
p['high']=p.BHhigh-p.high46
def holm(q):
 a=q.sort_values()
 return (a*np.arange(len(a),0,-1)).cummax().clip(upper=1).reindex(q.index)
rows=[]
for m in ['path','income','payments','joint','history','places','barrier','high','equal','double']:
 for l in (L[:2] if m in ['income','payments'] else L):
  z=p.loc[l,m].unstack(0);est=z.loc[0].mean();q=z.iloc[1:]
  W=q.var().mean();B=z.loc[0].var()*1.2 if l=='SHARE' else 0
  df=4*(1+W/B)**2 if B>0 else np.inf
  se=np.sqrt(W+B);rv=t(df) if B else norm
  mult=12 if m in ['path','income','payments'] else 68
  crit=rv.ppf(1-.025/mult)
  rows.append([m,l,est,se,df,q.count().min(),2*rv.sf(abs(est/se)),est-crit*se,est+crit*se,mult,est-1.96*se if not B else est-rv.ppf(.975)*se,est+1.96*se if not B else est+rv.ppf(.975)*se,q.mean(axis=1).quantile(.025),q.mean(axis=1).quantile(.975)])
a=pd.DataFrame(rows,columns='metric sample estimate se df valid raw lo hi family lo95 hi95 p025 p975'.split())
a['holm68']=holm(a.raw);a['holm12']=holm(a.raw.iloc[:12])
assert len(a)==68 and a.raw.notna().all()
a.to_csv('out/inference.csv',index=False)
print(last,a[['metric','sample','estimate','se','lo','hi','holm12','holm68']].head(20).round(5).to_string(index=False))
print(a[a.holm68<.05].groupby('metric').size(),a[a.valid<last][['sample','metric','valid']])
f=pd.concat([pd.read_csv(t) for t in sorted(glob.glob('out/refit_*.csv'))])
f['sample']=[label(k,i) for k,i in zip(f.study,f.part)]
f=f.groupby(['sample','draw','group']).mean(numeric_only=True).drop(columns='part')
g=f.xs('zh',level=2).copy()
g['positive3']=f.xs('ph',level=2).S3
g['positive4']=f.xs('ph',level=2).S4
g['chgZ']=g.S4-g.S3;g['chgP']=g.positive4-g.positive3;g['diff']=g.chgZ-g.chgP;g['restore']=g.freeze_zero-g.S4
G=g.groupby(level=0);r=G.mean().loc[L];r['median']=G['diff'].median()
r['negative']=g['diff'].lt(0).groupby(level=0).sum()
r['n']=G.size()
for k in ['diff','restore','S4','chgZ','chgP']:
 r[k+'025']=G[k].quantile(.025);r[k+'975']=G[k].quantile(.975);r[k+'MCSE']=G[k].sem()
assert draft or (r.n.eq(2000).all() and g.notna().all().all())
r.to_csv('out/fixed.csv')
print(r[['n','chgZ','chgP','restore','restore025','restore975','negative']].round(3))
