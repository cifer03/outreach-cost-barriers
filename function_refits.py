import os
for var in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS'):os.environ[var]='1'
import sys,pickle,time,numpy as np
from scipy.special import expit,logit
from scipy.stats import rankdata
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from multiprocessing import get_context
from pathlib import Path
root=Path('func')
def fit(x,y,w):
 b=np.zeros(x.shape[1]);b[0]=logit(np.clip(w@y/w.sum(),1e-5,1-1e-5))
 pen=np.eye(len(b));pen[0,0]=0
 for it in range(20):
  p=expit(x@b);step=np.linalg.solve((x.T*(w*p*(1-p)))@x+pen,x.T@(w*(y-p))-pen@b)
  b+=step/max(1,abs(step).max()/3)
  if abs(step).max()<1e-6:break
 return b
def score(x,y,w,z):
 sc=StandardScaler().fit(x)
 model=LogisticRegression(C=1,max_iter=1000).fit(sc.transform(x),y,sample_weight=w/w.mean())
 return model.predict_proba(sc.transform(z))[:,1]
def calc(pr,ratio,rank,func,y,w,m,groups):
 f=func>0
 scores=np.vstack([ratio,*pr,2*f-rank,f,-rank]);sel=np.zeros((6,3,len(y)))
 assert np.isfinite(scores).all()
 for j,_ in groups:
  k=np.ceil(m[j].sum()*np.array([.1,.2,.3]))
  for l,v in enumerate(scores):
   _,ix=np.unique(-v[j],return_inverse=True);c=np.bincount(ix,weights=m[j])
   sel[l][:,j]=np.clip((k[:,None]-(c.cumsum()-c))/np.maximum(1,c),0,1)[:,ix]
  assert np.allclose(sel[:,:,j]@m[j],k)
 ev=np.array([y*f,y*~f,y,f])*np.array([w,w,w,m])
 den=ev.sum(1);den[-1]=m.sum()
 out=100*(sel@ev.T)/np.where(den>0,den,np.nan)
 out[:,:,3]=100*(sel@(f*m))/(sel@m)
 return out
def run(sample,idx,seed):
 N,D=data[sample]
 rng=np.random.default_rng([7109,keys.index(sample),idx,seed])
 freq=np.bincount(rng.integers(N,size=N),minlength=N) if seed else np.ones(N,int)
 if sample=='MX':
  samples=[]
  for a,g in D:
   t=np.repeat(a,freq[g],axis=0)
   t[:,1]=rankdata(t[:,1])/len(t)
   x=t[:,:6];obs=t[:,7]>0;w=t[:,6]
   v=w/np.maximum(score(x,obs.astype(int),w,x),.01)
   weight=np.minimum(v,np.quantile(v[obs],.99))*obs
   samples.append((t,weight))
  z=np.concatenate([t for t,w in samples]);pr=np.zeros((2,len(z)))
  t,w=samples[0]
  for h in range(5):
   tr=(t[:,8]!=h)&(w>0);te=z[:,8]==h
   for l,cols in enumerate([[1,3,2],[1,3,2,4,5]]):
    pr[l,te]=score(t[tr][:,cols],(t[tr,9]>0).astype(int),w[tr],z[te][:,cols])
  out=[];start=0
  for t,w in samples:
   n=len(t);out.append(calc(pr[:,start:start+n],t[:,4],t[:,1],t[:,3],t[:,9]>0,w,np.ones(n),[(np.arange(n),None)]));start+=n
  return np.array(out)
 past=[];out=[]
 for i in (range(4) if sample=='KHP' else [idx]):
  X,R,ok,y,alive,g,groups,ff,b=D[i];n=len(y);m=np.ones(n);x=X.copy();w=np.zeros(n)
  for j,h in groups:
   if sample=='KHP':m[j]=freq[g[j]]
   elif seed:
    L=h.max()+1;m[j]=np.bincount(rng.integers(L,size=L),minlength=L)[h]
   _,ix=np.unique(X[j,1],return_inverse=True);cnt=np.bincount(ix,weights=m[j])
   x[j,1]=((cnt.cumsum()-.5*cnt)/m[j].sum())[ix]
   p=expit(R[j]@fit(R[j],ok[j].astype(float),alive[j]*m[j]));v=1/np.maximum(p,1e-6)
   w[j]=m[j]*ok[j]*np.minimum(v,np.quantile(np.repeat(v,(ok[j]*m[j]).astype(int)),.99))
  pack=(x,w,y,ff)
  if sample=='KHP':
   if i:train=[np.concatenate(z) for z in zip(*past)]
   past.append(pack)
   if not i:continue
  else:train=pack
  xx,ww,yy,tt=train;pr=np.zeros((2,n))
  for h in np.unique(ff):
   tr=(tt!=h)&(ww>0);te=ff==h
   for l,end in enumerate((4,6)):
    pr[l,te]=x[te,:end]@fit(xx[tr,:end],yy[tr].astype(float),ww[tr])
  out.append(calc(pr,X[:,4],x[:,1],x[:,2],y,w,m,groups))
 return np.array(out)
def task(a):
 sample,idx,start,end=a
 file=root/f'{sample}_{idx}_{start}.npy'
 if not file.exists():np.save(file,[run(sample,idx,s) for s in range(start,end)])
 return sample,idx,start
keys=['HRS','KHP','CNperson','CNhh','MX','SHARE']
if __name__=='__main__':
 labels=sys.argv[1:] or keys
 data={k:pickle.load(open(root/(k+'.pkl'),'rb')) for k in labels}
 tasks=[]
 for k in labels:
  for i in range(5 if k=='SHARE' else 1):
   a=run(k,i,0);np.save(root/f'{k}_{i}_0.npy',a[None]);print(k,i,a.mean(0)[:,1,:3].round(2),flush=True)
   tasks.extend([(k,i,j,j+20) for j in range(1,(501 if k=='SHARE' else 1001),20)])
 np.random.default_rng(712).shuffle(tasks)
 with get_context('fork').Pool(int(os.getenv('REFIT_JOBS', '3'))) as pool:
  for i,r in enumerate(pool.imap_unordered(task,tasks)):
   if i%10==0:print(i,len(tasks),time.time(),flush=True)
