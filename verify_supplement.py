"""Cross-check the supplemental analyses against separately fitted models."""
import numpy as np
import pandas as pd
from supplement import LABELS

def read(name,rows=None):
    a=pd.read_csv(name+'.csv')
    if rows is not None and len(a)!=rows:raise ValueError('Unexpected number of rows in '+name)
    return a

def close(x,y):
    np.testing.assert_allclose(x,y,rtol=1e-8,atol=1e-8,equal_nan=False)

core=read('contrast13',8)
th=read('thresholds',60).set_index(['study','capacity','contrast'])
def line(k,c,name='SPL-10'):
    return th.loc[(k,c,name),'estimate']
for _,a in read('HRS19',18).iterrows():
    if a.contrast!='SPL':close(a.estimate,line('HRS',a.capacity,a.contrast.replace('minus','SPL-')))
read('line_diagnostics',1)
r=np.load('reline.npy')
if r.shape!=(1000,2,2,3) or not np.isfinite(r).all():raise ValueError('KHP resampling incomplete')
for k,n in [('EU',1005),('CN',401)]:
    a=read(k+'40',n)
    if not np.isfinite(a).all().all():raise ValueError('Non-finite poverty-line draws')
for _,a in read('summary40',12).iterrows():
    close(a.change,line('SHARE' if a.study=='EU' else 'CNhh',a.capacity))
for k,study,n in [('CN','CNhh',5),('SHARE','SHARE',15)]:
    a=read(k+'21',n)
    sub=a[a.method_or_imp=='original'] if k=='CN' else a[a.line_or_scale==1]
    close(sub[['delta10','delta20','delta30']].mean(),[line(study,c) for c in (10,20,30)])
g=read('gaps24',10)
close(g[g.rule=='original'].gap20,core.estimate.iloc[[4,3]])
read('results24',8)
e=read('effects25')
close(e[(e.step=='income')&(e.capacity==20)].estimate,core.estimate.iloc[[4,3]])
if e.valid.min()<1:raise ValueError('No valid consumption draws')
a=read('mx30',18)
b=read('mx32').query("metric=='gap'")
close(b.original,a[a.scenario=='original'].gap)
close(b.revised,a[a.scenario!='original'].gap)
close(b.ranking_part+b.weights_part,b.revised-b.original)
close(b[b.capacity==.2].original,core.estimate.iloc[5:])
read('legacy20',24)
read('mxbal',18)
for k in ['HRS','KHP','SHARE','CNperson','CNhh','MX']:
    def audit(s):return read('audit_'+k+'_'+s).iloc[:,1:].to_numpy()
    flow=audit('flow')
    if (np.diff(flow,axis=1)>0).any():raise ValueError('Non-monotone flow for '+k)
    close(flow[:,-1],audit('demo')[:len(flow),0])
    u=audit('unknown')
    close(u[:,0],u[:,1:].sum(1))
    new=read('flow_'+k)
    eligible=flow[:,-1]
    if k=='SHARE':eligible=[eligible.mean()]
    if k=='KHP':eligible=[eligible[1:].sum()]
    if k=='MX':
        close(eligible[-1],read('flow_MX21',1).eligible.iloc[0])
        eligible=eligible[:-1]
    close(eligible,new.eligible)
    details=read('detail_'+k)
    if not np.isfinite(details).all().all():raise ValueError('Invalid list statistics')
    if k in ('HRS','KHP') and not np.isfinite(audit('missing')).all():raise ValueError('Invalid sensitivity scenarios')
obs=read('observation_refits')
for k,i in [('HRS',0),('KHP',1),('CNperson',3),('CNhh',4)]:
    close(obs[(obs.study==k)&(obs.scenario=='original')&(~obs.aligned)].gap.mean(),core.estimate.iloc[i])
print('Supplementary consistency checks passed')
