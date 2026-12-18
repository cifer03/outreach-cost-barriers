from pathlib import Path
import pickle,pandas as pd,numpy as np,io,zipfile
from scipy.special import expit,logit
from multiprocessing import get_context
s=Path(__file__).with_name('KHP.py').read_text()
raw={}
exec(s.split('def fit(')[0].replace(' h=h[h.H_INC',' raw[w]=a\n h=h[h.H_INC'))
s=Path(__file__).with_name('KHP.py').read_text()
exec(s[s.index('parent={}'):s.index('for l,i,a in data')])
H=[];references=[];cl=[];links=[];deaths=[]
for w,t,cpi in zip(range(2020,2025),'bcdef',[100,102.5,107.72,111.59,114.18]):
 z=zipfile.ZipFile(f'KHP+{w}_sas.zip')
 def read(k):
  a=pd.read_sas(io.BytesIO(z.read(t+'_'+k+'.sas7bdat')),format='sas7bdat');a.columns=a.columns.str.upper();return a
 h=read('hh').set_index('HHID');r=read('id')
 for p,g in raw[w].HHID.items():parent[root(('p',p))]=root(('h',g))
 h=h[h.H_INC_TOT.notna()&h.H_OOP.ge(0)&h.FAM_N.gt(0)&h.H_WGC.gt(0)].copy()
 h['net']=(h.H_INC_TOT*10000-h.H_OOP)/h.FAM_N/365;h=h.sort_values('net')
 H.append((h.net.values,(h.H_WGC*h.FAM_N).values,992.07*cpi/97.645,list(h.index)))
 if w>2020:
  a=data[w-2021][2]
  u=r[r.CH3_Y.notna()].drop_duplicates('PIDWON').set_index('PIDWON').reindex(a.index)
  de=raw[w].DEATH_I_YN.reindex(a.index).eq(1).values
  deaths.append(np.array([de,u.CH3_Y.notna().values]))
  print(w,de.sum(),u.CH3_Y.notna().sum(),sum(de&a.obs),sum(de&D[w-2021][2]),sum(u.CH3_Y.notna()&a.obs),sum(u.CH3_Y.notna()&D[w-2021][2]),flush=True)
  v=K[w].reindex(a.index);links.append((v.oop.to_numpy(),v.y.to_numpy()))

def ix(h):
 return np.array([clu.setdefault(root(('h',g)),len(clu)) for g in h])
clu={};cl=[ix(a.hh) for l,_,a in data];ref=[ix(h[-1]) for h in H];N=len(clu);print('reference clusters',N,flush=True)
study='KHP'
s=s[s.index('def fit('):s.index('   pred=np.zeros')]
s=s.replace('m[j]=freq[g[j]]','m[j]=freq[cl[i][j]]').replace('   pack=(x,w,y,b,ff)', '''   net,wt,c,_=H[i+1];cs=np.cumsum(wt*freq[ref[i+1]]);med=net[cs.searchsorted(cs[-1]/2)]
   line=max(2.15*c,1.15*c+.5*med)
   oop,inc=links[i];b=np.c_[b,(oop>0)&(oop>.4*(inc-line))]
   if not seed:assert np.array_equal(b[ok,2],b[ok,3])
   pack=(x,w,y,b,ff)''')
s+="""
   gains=[]
   for z in range(4):
    g1=[]
    for end in (4,6):
     pred=np.empty(n)
     for h in range(5):
      tr=(tt!=h)&(ww>0);te=ff==h
      pred[te]=x[te,:end]@fit(xx[tr,:end],bb[tr,z].astype(float),ww[tr])
     _,ix=np.unique(-pred,return_inverse=True);cnt=np.bincount(ix,weights=m)
     sel=np.clip((np.ceil(m.sum()*np.array([.1,.2,.3]))[:,None]-(cnt.cumsum()-cnt))/np.maximum(1,cnt),0,1)[:,ix]
     v=w*b[:,z];g1.append(100*(sel@v)/v.sum())
    gains.append(g1[1]-g1[0])
   out.append(np.array(gains)[2:,None]-np.array(gains)[None,:2])
 return np.mean(out,axis=0)
"""
exec(s)
print('point',run((0,0)),flush=True)
with get_context('fork').Pool(3) as pool:
 z=np.array(pool.map(run,[(0,i) for i in range(1,1001)]))
np.save('reline.npy',z);print(np.percentile(z,[2.5,97.5],axis=0).round(2))
