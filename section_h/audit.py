from piv import *
from pathlib import Path
import docx,re,glob
from scipy.stats import norm
logs=[]
def check(s,b):
 assert b,s
 print(s);logs.append(s)
f=read('paired')
check('28,014 paired rows including 14 original estimates',len(f)==28014 and not f.duplicated(['key','imp','draw','period']).any() and f.groupby('draw').size().eq(14).all())
def match(k,x):
 o=e.loc[k].loc[L[:len(x)]].estimate
 check(k+' checked against point estimates',np.allclose(o,x,atol=1e-9))
match('path',a['36']-a['45']);match('joint',a['46']-a['35'])
match('history',h.loc[L,'barrier_only']-h.loc[L,'high_only'])
for k,n in [('places','zero_share'),('barrier','barrier_cov'),('high','high_cov')]:match(k,[s.loc['BH50',l][n]-s.loc['46',l][n] for l in L])
for k in ['equal','double']:match(k,v[k])
for k,col in [('income','addIncome'),('payments','addPay')]:match(k,(t['spl'+col]-t['std'+col]).loc[L[:2]])
for size in [12,68]:
 x=e.iloc[:size].sort_values('raw')
 check(str(size)+' Holm P values independently recalculated',np.allclose(x['holm'+str(size)],np.array([min(1,max((size-j)*x.raw.iloc[j] for j in range(i+1))) for i in range(size)])))
check('2,000 refits per setting',r.n.eq(2000).all())
check('All core contrasts have 2,000 draws',e.iloc[:12].valid.eq(2000).all())
check('Full set of Section H tests', len(e)==68 and e.index.is_unique and e.family.eq(12).sum()==12)
check('Final retention by analysis',len(r)==8 and r.index.is_unique and r[['S3','S4','positive3','positive4']].notna().all().all())
for study,parts in [('HRS',1),('KHP',3),('SHARE',5),('CNperson',1),('CNhh',1),('MX',3)]:
    draws=read('refit_'+study)
    check(study+' complete refit grid',len(draws)==parts*3*2000
          and draws.study.eq(study).all() and set(draws.group)=={'zero','zh','ph'}
          and set(draws.draw)==set(range(1,2001)) and draws.part.nunique()==parts
          and not draws.duplicated(['part','draw','group']).any())
