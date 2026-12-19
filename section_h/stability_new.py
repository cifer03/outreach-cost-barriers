import numpy as np,pandas as pd,sys,pickle
from scipy.special import expit,logit
from scipy.stats import rankdata
from pathlib import Path
from multiprocessing import Pool
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
study=sys.argv[1]
N,D=pickle.load(open('func/'+study+'.pkl','rb'))
if study!='MX':
 s=Path('src/'+study+'.py').read_text()
 s=s[s.index('def fit('):s.index('   pack=')].replace('rank(X[j,1],u[j])','rank(X[j,1],np.ones(len(j)))').replace('rng.integers(4173,size=4173)','rng.integers(N,size=N)')
 exec(s+'''
   pack=x,w,y,b,ff
   if study=='KHP':
    if i:train=[np.concatenate(z) for z in zip(*past)]
    past.append(pack)
    if not i:continue
   else:train=pack
   xx,ww,yy,bb,tt=train
   pred=np.zeros((3,n))
   for h in np.unique(ff):
    tr=(tt!=h)&(ww>0);te=ff==h
    for l in [0,1]:
     e=4+2*l
     beta=fit(xx[tr,:e],yy[tr].astype(float),ww[tr])
     pred[l,te]=x[te,:e]@beta
     if l:pred[2,te]=beta[-1]
   out.append((i,pred))
 return out
''')
else:
 tests=[a for a,h in D];x=tests[0];g=pd.factorize(D[0][1])[0];n=g.max()+1
 rng=np.random.default_rng(3400)
 reps=[np.arange(len(x))]+[np.repeat(np.arange(len(x)),np.bincount(rng.integers(n,size=n),minlength=n)[g]) for k in range(2000)]
 def model(t,c,y,w):
  sc=StandardScaler().fit(t[:,c]);m=LogisticRegression(C=1,max_iter=1000).fit(sc.transform(t[:,c]),y,sample_weight=w/w.mean())
  return sc,m
 def run(arg):
  j,seed=arg
  a=x[reps[seed]];c=[0,1,2,3,4,5];z=a.copy();z[:,1]=np.load('newMX0.npz')['r'][reps[seed]]
  sc,m=model(z,c,z[:,7],z[:,6]);w=z[:,6]/np.maximum(m.predict_proba(sc.transform(z[:,c]))[:,1],.01)
  w=np.minimum(w,np.quantile(w[z[:,7]>0],.99))
  res=[np.zeros((3,len(t))) for t in tests]
  for h in range(5):
   tr=(z[:,8]!=h)&(z[:,7]>0)
   for k,c in enumerate([[1,3,2],[1,3,2,4,5]]):
    sc,m=model(z[tr],c,z[tr,9]>0,w[tr])
    for i,t in enumerate(tests):
     te=t[:,8]==h;u=t[te][:,c];u[:,0]=mxrank[i][te]
     res[i][k,te]=m.decision_function(sc.transform(u))
     if k:res[i][2,te]=m.coef_[0,-1]/sc.scale_[-1]
  return list(enumerate(res))
 mxrank=[np.load('newMX%d.npz'%i)['r'] for i in range(3)]
def select(a,gs):
 out=np.zeros_like(a)
 for j in gs:
  x=a[:,j];k=int(np.ceil(len(j)*.2));c=np.partition(x,-k,axis=1)[:,[-k]]
  t=x>c;e=x==c;out[:,j]=t+e*((k-t.sum(1))/e.sum(1))[:,None]
 return out
cache={};ids=range(5 if study=='SHARE' else 1)
for j in ids:
 for i,p in run((j,0)):
  d=np.load('new'+study+str(i)+'.npz');gs=[np.where(d['g']==l)[0] for l in np.unique(d['g'])]
  xx=D[i][0];high=(xx[:,2]>0)|(xx[:,3]>0);zero=xx[:,5]>0
  orig=select(p[:2],gs)
  assert np.allclose(expit(p[:2]) if study=='MX' else p[:2],d['p'][:2])
  cache[i]=(p,gs,zero,high,orig)
def task(arg):
 rows=[]
 for i,q in run(arg):
  p,gs,z,h,base=cache[i]
  delta=(q[2]-p[2])*z
  sel=select(np.array([q[0],q[1],q[1]-delta,p[1]+delta]),gs)
  for label,m in [('zero',z),('zh',z&h),('ph',~z&h)]:
   b=base[[0,1,1,1]][:,m]
   ret=100*np.minimum(sel[:,m],b).sum(1)/b.sum(1)
   rows.append([study,i,arg[1],label,*ret,q[2,z].mean(),p[2,z].mean(),np.abs(delta[z]).mean(),100*sel[1,z].sum()/sel[1].sum()])
 return rows
if __name__=='__main__':
 with Pool(int(sys.argv[2])) as pool:
  rows=[x for r in pool.imap(task,[(j,k) for k in range(1,2001) for j in ids]) for x in r]
 pd.DataFrame(rows,columns='study part draw group S3 S4 freeze_zero vary_zero beta base_beta meanAbsShift zeroShare'.split()).to_csv('out/refit_'+study+'.csv',index=False)
