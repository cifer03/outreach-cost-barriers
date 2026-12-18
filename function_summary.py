import numpy as np,pandas as pd
from pathlib import Path
from scipy.stats import t
import sys
root=Path('func')
samples=['US','KR','EU','CNp','CNh','MX12','MX15','MX18']
rules=['S2','S3','S4','Need','Lottery','Income']
strata=['limited','independent','all','slotsLimited']
def holm(p):
 i=np.argsort(p);z=np.maximum.accumulate(p[i]*np.arange(len(p),0,-1))
 return np.minimum(1,z[np.argsort(i)])
def load(k,j):
 starts=[0]+list(range(1,501 if k=='SHARE' else 1001,20))
 a=np.concatenate([np.load(root/f'{k}_{j}_{s}.npy') for s in starts])
 assert len(a)==(501 if k=='SHARE' else 1001)
 return a
def pooled(a):
 # Rows: original estimate, paired bootstrap; columns: imputations
 v=a[0].mean();m=a.shape[1];d=a[1:];valid=np.isfinite(d).sum(0)
 W=np.nanvar(d,axis=0,ddof=1).mean();B=(1+1/m)*np.var(a[0],ddof=1) if m>1 else 0
 df=(m-1)*(1+W/B)**2 if B>0 else np.inf
 se=np.sqrt(W+B);z=t.ppf(.975,df)*se
 p=2*t.sf(abs(v)/se,df) if se>1e-9 else (1 if abs(v)<1e-9 else np.nan)
 lo,hi=np.nanpercentile(d,[2.5,97.5]) if m==1 else [v-z,v+z]
 return [v,se,v-z,v+z,p,lo,hi,valid.sum(),m,len(d)]
def collect():
 out=[];raw=[];checks=[]
 ref=pd.read_csv('equity.csv').set_index(['sample','capacity','rule','stratum'])
 for k,lab in zip(['HRS','KHP','SHARE','CNperson','CNhh','MX'],[['US'],['KR'],['EU'],['CNp'],['CNh'],['MX12','MX15','MX18']]):
  a=np.stack([load(k,i) for i in range(5 if k=='SHARE' else 1)],axis=1)
  for idx,s in enumerate(lab):
   z=a[:,:,idx] if k=='MX' else a.mean(2)
   assert np.nanmin(z)>-1e-7 and np.nanmax(z)<100.000001
   for c,cap in enumerate([10,20,30]):
    x=z[:,:,:,c,:]
    for i,rule in enumerate(rules):
     for j,sub in enumerate(strata):
      raw.append([s,cap,rule,sub,*pooled(x[:,:,i,j])])
      if j<2 and rule!='Lottery':
       prev=ref.loc[(s,cap,rule,sub),'barrierCoverage']
       checks.append([s,cap,rule,sub,x[0,:,i,j].mean(),prev])
    for i,j in [(1,0),(1,3),(1,4),(1,5),(2,1),(3,0),(3,4)]:
     diff=x[:,:,i]-x[:,:,j]
     for h,sub in enumerate(strata+['interaction']):
      u=diff[:,:,h] if h<4 else diff[:,:,0]-diff[:,:,1]
      out.append([s,cap,rules[i]+'-'+rules[j],sub,*pooled(u)])
 cols='estimate se waldL waldU p lo hi nValid imputations B'.split()
 contrasts=pd.DataFrame(out,columns=['sample','capacity','contrast','group']+cols)
 for _,g in contrasts.groupby(['capacity','contrast','group']):
  contrasts.loc[g.index,'holm8']=holm(g.p.to_numpy())
 for _,g in contrasts.groupby(['contrast','group']):
  contrasts.loc[g.index,'holm24']=holm(g.p.to_numpy())
 test=contrasts.query('capacity==20 and ((contrast=="S3-S2" and group=="interaction") or (contrast=="S3-Need" and group=="all"))')
 contrasts.loc[test.index,'holm16']=holm(test.p.to_numpy())
 table=pd.DataFrame(raw,columns=['sample','capacity','rule','group']+cols).drop(columns='p')
 qa=pd.DataFrame(checks,columns='sample capacity rule group refit prior'.split())
 qa['delta']=qa.refit-qa.prior
 print('QA',len(qa),qa.delta.abs().max());print(qa[qa.delta.abs()>1e-5].head())
 for name,d in [('coverage',table),('contrasts',contrasts),('validation',qa)]:
  d.to_csv(root/(name+'.csv'),index=False)
 print(test.assign(holm16=contrasts.holm16)[['sample','contrast','estimate','lo','hi','p','holm8','holm16','holm24']].round(4).to_string(index=False))
if __name__=='__main__':collect()
