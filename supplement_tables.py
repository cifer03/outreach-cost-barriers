"""Create tidy summaries from the legacy and current analysis modules."""
import numpy as np
import pandas as pd
from supplement import LABELS
from pathlib import Path

def read(name):return pd.read_csv(name+'.csv')
def save(name,rows,cols):
    d=pd.DataFrame(rows,columns=cols.split())
    d.to_csv(Path('summaries')/(name+'.csv'),index=False)
Path('summaries').mkdir(exist_ok=True)
th=read('thresholds').set_index(['study','capacity','contrast'])
hr=read('HRS19').set_index(['method','contrast','capacity'])
kr=np.percentile(np.load('reline.npy'),[2.5,97.5],axis=0)
s3=[]
for study,k in [('USA','HRS'),('South Korea','KHP')]:
    for i,c in enumerate([10,25]):
        for j,cap in enumerate([10,20,30]):
            point=th.loc[(k,cap,'SPL-'+str(c)),'estimate']
            for l,rule in enumerate(['fixed','reestimated']):
                if k=='HRS':bounds=hr.loc[(rule,'minus'+str(c),cap),['lo','hi']].values
                else:bounds=kr[:,l,i,j]
                s3.append([study,c,cap,point,rule,*bounds])
save('S06',s3,'setting income_threshold capacity change line lower upper')
groups=['HRS','KHP','SHARE','CNperson','CNhh','MX']
cols={'flow':'source frame age_eligible known no_barrier income spending eligible',
      'demo':'eligible age_mean age_sd age80 female limited poor zero',
      'unknown':'unknown death_or_flag other1 other2 residual',
      'smd':'age_obs age_missing age_smd poor_obs poor_missing poor_smd rank_obs rank_missing rank_smd',
      'missing':'capacity k1 k2 k4 k8 k32 k64'}
for tag,names in cols.items():
    frames=[]
    for k in groups:
        if k=='MX' and tag not in ['flow','demo','unknown']:continue
        if tag=='missing' and k not in ('KHP','HRS'):continue
        d=read('audit_'+k+'_'+tag)
        d.columns=['part']+names.split()[:len(d.columns)-1]
        if tag=='unknown' and 'residual' not in d.columns:d=d.rename(columns={'other2':'residual'})
        d.insert(0,'study',k)
        frames.append(d)
    pd.concat(frames,ignore_index=True).to_csv('summaries/'+tag+'.csv',index=False)
balance=[]
for i,k in enumerate(groups):
    if k=='MX':
        parts=[(LABELS[5+j],a) for j,(_,a) in enumerate(read('mxbal').groupby('start'))]
    else:
        a=read('audit_'+k+'_balance')
        a.columns=['part','variable','before','after']
        parts=[(LABELS[i],a)]
    for name,a in parts:
        balance.append([name,*a[['before','after']].abs().max(),a.loc[a.after.abs().idxmax(),'variable']])
save('S13',balance,'setting before after largest_residual')
detail=[]
for i,k in enumerate(groups):
    d=read('detail_'+k).drop(columns='part')
    if k!='MX':d=d.mean().to_frame().T
    for j,values in enumerate(d.values):detail.append([LABELS[i+j],*values])
save('S33_S35',detail,'setting overlap stable3 stable4 low limited zero selection')
