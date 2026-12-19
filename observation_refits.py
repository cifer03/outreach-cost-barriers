"""Additional observation-model sensitivities reported in Tables S13 and S17."""
from pathlib import Path
import numpy as np,pandas as pd
base_dir=Path(__file__).resolve().parent
records=[]
def collect(i,x,R,ok,alive,w,sel,y,b):
    if study=='KHP' and i==0:return
    use=alive.astype(bool)
    residual=max(abs(np.average(z,weights=w)-z[use].mean())/z[use].std()
                 for z in [R[:,1 if study=='KHP' else 6],*x[:,1:].T])
    def value(a,ev):
        return 100*(a@(w*ev))/(w@ev)
    da=sel[1,1]-sel[0,1];dh=sel[3,1]-sel[2,1]
    if not align:original[i]=sel.copy()
    err=(sel[:2,1]!=original[i][:2,1])[:,ok&(y>0)].sum(axis=1)
    records.append([study,scenario,align,i,residual,value(da,y),value(dh,b[:,0]),
                    value(original[i][1,1]-original[i][0,1],y),*err])
for study in ('KHP','CNhh','CNperson','HRS'):
    s=(base_dir/(study+'.py')).read_text().split('\nimport os\nfrom multiprocessing')[0]
    s=s.replace(" h=h[h.H_INC"," A[w]=a;T[w]=load('id').set_index('PIDWON')\n h=h[h.H_INC")
    s=s.replace("columns=['hhidpn']+[","columns=['hhidpn','r15iwstat']+[")
    s=s.replace('   ev=np.array([b[:,0]', '   collect(i,x,R,ok,alive,w,sel,y,b)\n   ev=np.array([b[:,0]')
    ns={'collect':collect,'A':{},'T':{}}
    exec(s,ns)
    D=ns['D']
    saved=[(a[2].copy(),a[4].copy(),a[1].copy()) for a in D]
    if study.startswith('CN'):
        death=ns['read']('H_CHARLS_D_Data.zip','H_CHARLS_D_Data',['r3iwstat']).r3iwstat
    if study=='HRS':death=ns['h'].r15iwstat
    for scenario in (['original','individual','broad'] if study=='KHP' else ['original','exclude']):
        original={}
        for align in ([False,True] if study.startswith('CN') else [False]):
            for j,x in enumerate(D):
                if study=='KHP':
                    l,_,b=ns['data'][j];w=int(l)+1
                    m=ns['A'][w].DEATH_I_YN.reindex(b.index).eq(1)
                    if scenario=='broad':m=m|ns['T'][w].CH1.reindex(b.index).isin([12,21])
                else:m=death.reindex(ns['d'].index).isin([5,6])
                excluded=m.values&(scenario!='original')
                x[2][:]=saved[j][0]&~excluded
                x[4][:]=saved[j][1]*(~excluded)
                x[1][:]=saved[j][2]
                if align:x[1][:,3:5]=x[0][:,4:6]
            ns['run']((0,0))
res=pd.DataFrame(records,columns='study scenario aligned part residual barrier high evaluation_only changed3 changed4'.split())
res['gap']=res.high-res.barrier
res.to_csv('observation_refits.csv',index=False)
print(res.groupby(['study','scenario','aligned']).gap.mean())
