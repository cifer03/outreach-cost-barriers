from pathlib import Path
import sys,numpy as np,pandas as pd
from multiprocessing import Pool
cn=sys.argv[1]=='CN'
src=Path(__file__).with_name('charls_source.py' if cn else 'eu_source.py').read_text().split('#START15#')[-1].split('counts=[]')[0]
hold=[]
src=src.replace('  extra.append((d.ratio','  hold.append(d.copy())\n  extra.append((d.ratio')
src=src[:src.index('  for j,h in groups:',src.index('def run('))]+'  m=draw(i,seed,b)\n'+src[src.index('  for mode in [0]',src.index('def run(')):]
exec(src)
if cn:
 hold=[v.assign(net=net,wt=1.,country=0)];data=[('cn',0,d.assign(hh=d.communityID,country=0))]
plans=[]
for i,h in enumerate(hold):
 a=data[i][2];orig=D[i][-1];orig[:,1]=orig[:,2]
 ref=h[(h.wt>0)&h.net.notna()].sort_values('net')
 hh=ref.communityID if cn else ref.hhid6
 assert not hh.isna().any()
 parts=[]
 for ct in a.country.unique():
  ia=np.flatnonzero(a.country.values==ct);ids=a.index[ia]
  t=ref[ref.country==ct];ha=a.hh.iloc[ia].astype(str);hr=hh.loc[t.index].astype(str)
  par={}
  def root(k):
   while k in par:k=par[k]
   return k
  if not cn:
   link=hr.reindex(ids).dropna()
   for x1,x2 in zip(ha.loc[link.index],link):
    u1,u2=root('A'+x1),root('B'+x2)
    if u1!=u2:par[u2]=u1
   labels=[root('A'+x) for x in ha]+[root('B'+x) for x in hr]
  else:
   link=hr.reindex(ids).dropna()
   print('community differences',sum(ha.loc[link.index]!=link))
   labels=list(ha)+list(hr)
  code=pd.factorize(np.array(labels))[0];j=len(ia)
  x1=daily.reindex(ids).values if cn else h.y.reindex(ids).values
  x2=(q*daily).reindex(ids).values if cn else h.oop.reindex(ids).values
  parts.append((ia,code[:j],code[j:],code.max()+1,t.net.values,t.wt.values,x1,x2))
 plans.append(parts)
def draw(i,seed,b):
 rng=np.random.default_rng(seed);m=np.zeros(len(b));ll=[]
 for ia,ga,gr,n,x,w,inc,oop in plans[i]:
  f=np.bincount(rng.integers(n,size=n),minlength=n) if seed else np.ones(n,dtype=int)
  m[ia]=f[ga]
  if cn:mid=np.median(np.repeat(x,f[gr]))
  else:
   cw=np.cumsum(w*f[gr]);mid=x[np.searchsorted(cw,cw[-1]/2)]
  c=conv if cn else 1.;ln=max(2.15*c,1.15*c+.5*mid);ll.append(ln)
  b[ia,2]=(oop>0)&(oop>.4*(inc-ln))
 draw.lines=ll
 return m
def one(arg):
 i,j=arg;z=run(arg);b=D[i][-1];ok=D[i][2]
 return [i,j,*list(z[1]-z[0]),*list(z[2]-z[0]),int(((b[:,2]!=b[:,1])&ok).sum()),*draw.lines]
r0=[one((i,0)) for i in range(len(D))]
print(np.mean([r[2:9] for r in r0],axis=0),flush=True)
assert all(r[8]==0 for r in r0)
with Pool(2 if cn else 6) as pool:
 out=pool.map(one,[(i,j) for i in range(len(D)) for j in range(1,401 if cn else 201)],chunksize=5)
pd.DataFrame(r0+out,columns='imp seed fixed10 fixed20 fixed30 revised10 revised20 revised30 changes'.split()+['line_'+str(k) for k in data[0][2].country.unique()]).to_csv(sys.argv[1]+'40.csv',index=False)
