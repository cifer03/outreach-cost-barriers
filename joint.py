import numpy as np,pandas as pd
from scipy.stats import rankdata
from pathlib import Path
from scipy.special import expit
rows=[];counts=[];eq=[]
for label,ids in dict(US=['HRS0'],KR=['KHP1','KHP2','KHP3'],EU=['SHARE'+str(i) for i in range(5)],CNp=['CNperson0'],CNh=['CNhh0'],MX12=['MX0'],MX15=['MX1'],MX18=['MX2']).items():
 for file in ids:
  assert Path('new'+file+'.npz').exists()
  z=np.load('new'+file+'.npz');p,w,y,b,r,f,g,sx=[z[k] for k in 'p w y b r f g sx'.split()]
  y=y>0;b=b>0;ok=w>0;n=len(w);assert n==len(sx)
  names=['S3','S4','S5','S6','S2','Income','Need']+['B%03d'%a for a in range(0,101,5)]+["Basic50","Prob50","Guard50"]
  groups=[np.where(g==i)[0] for i in np.unique(g)]
  masks=[y,b,y&~b,~y&b,y&b,~y&~b]
  counts.append([label,file,n,ok.sum(),*[sum(ok&m) for m in masks]])
  ev=w*np.array(masks)
  strata={'low':r<=.2,'other':r>.2,'sex1':sx==1,'sex2':sx==2,'limited':f>0,'independent':f==0,'zero':p[4]==0,'positive':p[4]>0}
  for cap in [10,20,30]:
   sel=np.zeros((len(names),n))
   for j in groups:
    k=int(np.ceil(len(j)*(cap/100)))
    ra,rb=rankdata(p[[1,3]][:,j],axis=1)
    pr=p[[1,3]][:,j] if label.startswith("MX") else expit(p[[1,3]][:,j])
    scores=np.vstack([p[:,j],-r[j],2*(f[j]>0)-r[j],*[a*ra+(100-a)*rb for a in range(0,101,5)] ,rankdata(p[[0,2]][:,j],axis=1).mean(0),pr.mean(0)])
    cut=np.partition(scores,-k,axis=1)[:,[-k]]
    m=scores>cut;t=scores==cut
    sel[:-1,j]=m+t*((k-m.sum(1))/t.sum(1))[:,None]
    for flag in [True,False]:
     ix=(p[4,j]==0)==flag
     if not ix.any():continue
     v=scores[17,ix];quota=sel[1,j[ix]].sum()
     _,inverse,ct=np.unique(-v,return_inverse=True,return_counts=True)
     sel[-1,j[ix]]=np.clip((quota-(ct.cumsum()-ct))/ct,0,1)[inverse]
    assert np.isclose(sel[-1,j]@(p[4,j]==0),sel[1,j]@(p[4,j]==0))
   assert np.allclose(sel.sum(1),sel[0].sum()) and np.allclose(sel[7],sel[3]) and np.allclose(sel[-4],sel[1])
   cv=100*(sel@ev.T)/np.where(ev.sum(1)>0,ev.sum(1),np.nan)
   for i,rule in enumerate(names):
    rows.append([label,file,cap,rule,*cv[i],100*np.abs(sel[i]-sel[1]).sum()/2/sel[1].sum()])
    if rule in ['S2','S3','S4','S6','B050','Guard50','Prob50','Basic50','Income','Need']:
     for sub,m in strata.items():
      d=ev[0]*m
      eq.append([label,file,cap,rule,sub,(m&ok&y).sum(),100*(sel[i]@m)/sel[i].sum(),100*(sel[i]@d)/d.sum() if d.sum() else np.nan])
def tab(x,cols):return pd.DataFrame(x,columns=cols.split())
c=tab(counts,'sample part eligible paired barrier high barrierOnly highOnly both neither')
assert (c.paired==c.iloc[:,6:].sum(axis=1)).all()
print(c.to_string(index=False))
c.to_csv('counts.csv',index=False)
e=tab(eq,'sample part capacity rule stratum barrierN slotsPct barrierCoverage')
e.to_csv('subgroups.csv',index=False)
e.groupby(['sample','capacity','rule','stratum']).mean(numeric_only=True).to_csv('equity.csv')
a=tab(rows,'sample part capacity rule barrier high barrierOnly highOnly both neither changedVsS4')
a.to_csv('parts.csv',index=False)
a=a.groupby(['sample','capacity','rule'],sort=False).mean(numeric_only=True).reset_index()
a['frontier']=False
for _,q in a.groupby(['sample','capacity']):
 v=q[['barrier','high']].values
 a.loc[q.index,'frontier']=[not ((v>=u).all(1)&(v>u).any(1)).any() for u in v]
a.to_csv('results.csv',index=False)
for lab,q in a.query('capacity==20').groupby('sample'):
 t=q.set_index('rule')
 print(lab, np.round([t.high.S6-t.high.S5,t.barrier.S4-t.barrier.S3,t.barrierOnly.S3-t.barrierOnly.S2],2),t.loc[['S2','S3','S4','B050','S6','Income','Need'],['barrier','high']].round(1).values.tolist())
