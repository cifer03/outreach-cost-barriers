import numpy as np,pandas as pd,pickle
from scipy.stats import rankdata
from function_refits import fit
from pathlib import Path
L=['USA','Korea','SHARE','China_ind','China_hh','Mexico12','Mexico15','Mexico18']
M=dict(zip(L,[['HRS0'],['KHP1','KHP2','KHP3'],['SHARE'+str(i) for i in range(5)],['CNperson0'],['CNhh0'],['MX0'],['MX1'],['MX2']]))
def take(s,k,avail=None):
 if avail is None:avail=np.ones(len(s))
 _,ix=np.unique(-s,return_inverse=True)
 c=np.bincount(ix,weights=avail)
 return avail*np.clip((k-c.cumsum()+c)/np.where(c>0,c,1),0,1)[ix]
def mean(t,m):return 100*(t.astype(float)@m)/m.sum() if m.sum()>0 else np.nan
def main():
 scen=[];edge=[];classes=[]
 for label,ids in M.items():
  for file in ids:
   z=np.load('new'+file+'.npz');p,w,y,b,g,r=[z[k] for k in 'p w y b g r'.split()]
   groups=[np.flatnonzero(g==i) for i in np.unique(g)]
   zero=p[4]==0
   key=file[:-1];ix=int(file[-1])
   N,D=pickle.load(open('func/'+key+'.pkl','rb'))
   X=D[ix][0];need=(X[:,2]>0)|(X[:,3]>0)
   if label in ['USA','Korea']:
    past=[]
    for h in range(ix+1):
     x,R,obs,cy,alive,cg,gr,fold,B=D[h];x=x.copy()
     if key=='KHP' and h==0:
      x[:,1]=(rankdata(x[:,1])-.5)/len(x)
      from scipy.special import expit
      v=1/np.maximum(expit(R@fit(R,obs.astype(float),alive.astype(float))),1e-6)
      ww=obs*np.minimum(v,np.quantile(v[obs>0],.99))
     else:
      dh=np.load('new'+key+str(h)+'.npz');x[:,1]=dh['r'];ww=dh['w']
     past.append((x,B,fold,ww))
    xx,bb,tt,wt=[np.concatenate(t) for t in zip(*(past[:-1] if ix else past))]
    sp=np.zeros((3,len(w)))
    for j,c in enumerate([[0,1],[0,1,2,3],[0,1,2,3,4,5]]):
     for h in np.unique(fold):
      tr=(tt!=h)&(wt>0);te=fold==h
      sp[j,te]=x[te][:,c]@fit(xx[tr][:,c],bb[tr,2].astype(float),wt[tr])
    k=np.ceil(.2*len(w));se=np.array([take(v,k) for v in sp])
    assert np.all(b==B[:,0])
    for cl,mask in zip(['Both','Only10','OnlySPL','Neither','SPL','10'],[b&B[:,2],b&~B[:,2],~b&B[:,2],~b&~B[:,2],B[:,2],b]):
     mask=mask&(w>0)
     classes.append([label,file,cl,mask.sum(),np.median(r[mask])*100,100*np.mean(r[mask]<=.2),100*np.mean(np.expm1(p[4,mask])>.1),100*zero[mask].mean(),*mean(se,w*mask)])
   for cap in [10,20,30]:
    rules=['35','45','36','46','S3','S4','S5','S6']
    R={};e=np.zeros(len(y));frac=np.zeros(len(y))
    for j in groups:
     k=np.ceil(cap/100*len(j));s=p[:4,j];a,c,d,f=rankdata(s,axis=1)
     acts=[take(v,k) for v in [a+d,c+d,a+f,c+f,*s]]
     e[j]=(len(j)-c+.5)/len(j)
     frac[j]=np.abs(c-(len(j)-k+.5))/len(j)
     rr=rules[:]
     for share in [.25,.5,.75]:
      for order in ['BH','HB']:
       q1,q2,n=(c,f,k*share) if order=='BH' else (f,c,k*(1-share))
       one=take(q1,n);two=take(q2,k-n,1-one);acts.append(one+two);rr.append(order+str(int(share*100)))
     for name,alloc in zip(rr,acts):
      assert abs(alloc.sum()-k)<1e-5 and alloc.max()<1.00001
      R.setdefault(name,np.zeros(len(w)))[j]=alloc
    for name,sel in R.items():
     scen.append([label,file,cap,name,mean(zero,sel),mean(sel,w*y),mean(sel,w*b),mean(sel,w*y*zero),mean(sel,need*zero)])
    if cap==20:
     for mname,m in [('zh',need&zero),('ph',need&~zero),('zero',zero)]:
      edge.append([label,file,mname,m.sum(),mean(frac<=.02,m),mean(frac<=.05,m),mean(frac<=.05,m*R['S4']),mean(R['S3'],m),mean(R['S4'],m),mean(R['S5'],m),mean(R['S6'],m)])
 for name,t,c,keys in [('scenarios',scen,'sample part capacity rule zero_share barrier_cov high_cov zero_bar_cov zh_selection',['sample','capacity','rule']),('cutoff',edge,'sample part group n near2 near5 selected_near5 S3 S4 S5 S6',['sample','group']),('reclass',classes,'sample part class n income_median bottom20 past_high past_zero SPL_income SPL_base SPL_extended',['sample','class'])]:
  df=pd.DataFrame(t,columns=c.split())
  if name=='scenarios':df.loc[(df['sample']=='Korea'),'zero_bar_cov']=np.nan
  df.to_csv('out/'+name+'_parts.csv',index=False)
  if name=='reclass':continue
  df.groupby(keys,sort=False).mean(numeric_only=True).to_csv('out/'+name+'.csv')
if __name__=='__main__':main()
