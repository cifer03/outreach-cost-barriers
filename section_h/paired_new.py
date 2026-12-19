from pathlib import Path
import pandas as pd
s=Path('src/function_refits.py').read_text()
exec(s[:s.index('def calc')])
s=s[s.index('def run('):s.index('def task(')]
s=s.replace('(2,len(z))','(4,len(z))').replace('enumerate([[1,3,2],[1,3,2,4,5]])','enumerate([[1,3,2],[1,3,2,4,5]]*2)').replace('(t[tr,9]>0)','((t[tr,9]>0) if l<2 else (t[tr,10]>.1))').replace('t[:,9]>0,w,','t[:,9]>0,t[:,10]>.1,w,')
s=s[:s.index('  pack=')]+'''
  pack=(x,w,y,ff,b)
  if sample=='KHP':
   if i:train=[np.concatenate(z) for z in zip(*past)]
   past.append(pack)
   if not i:continue
  else:train=pack
  xx,ww,yy,tt,bb=train
  sdg=sample in ['HRS','KHP']
  specs=[(yy,4),(yy,6),(bb[:,0],4),(bb[:,0],6)]
  if sdg:specs+=[(bb[:,k],c) for k in [0,2] for c in [[0,1],[0,2,3],4,6,[0,2,3,4,5]]]
  pr=np.zeros((len(specs),n))
  for h in np.unique(ff):
   tr=(tt!=h)&(ww>0);te=ff==h
   for l,(target,e) in enumerate(specs):
    c=slice(e) if isinstance(e,int) else e
    pr[l,te]=x[te][:,c]@fit(xx[tr][:,c],target[tr].astype(float),ww[tr])
  out.append(calc(pr,X[:,4],x[:,1],x[:,2],y,b[:,0],w,m,groups,b[:,2] if sdg else None))
 return np.array(out)
'''
exec(s)
def alloc(v,m):
 _,ix=np.unique(-v,return_inverse=True);cnt=np.bincount(ix,weights=m)
 return np.clip((np.ceil(.2*m.sum())-(cnt.cumsum()-cnt))/np.maximum(cnt,1),0,1)[ix]
def take(v,m,k):
 _,ix=np.unique(-v,return_inverse=True);cnt=np.bincount(ix,weights=m)
 return np.clip((k-cnt.cumsum()+cnt)/np.where(cnt>0,cnt,1),0,1)[ix]
def extra(pr,m,groups,ratio,func,rank,w,y,b):
 s=np.zeros((3,len(m)))
 for j,_ in groups:
  k=np.ceil(.2*m[j].sum())
  f=take(pr[1,j],m[j],k/2)
  s[0,j]=f+(1-f)*take(pr[3,j],m[j]*(1-f),k/2)
  s[1,j]=take(pr[0,j],m[j],k)
  s[2,j]=take(2*(func[j]>0)-rank[j],m[j],k)
 def rate(x,w):return 100*(x@w)/w.sum() if w.sum()>0 else np.nan
 a=s[0];ans=[rate(ratio==0,m*a),rate(a,w*y),rate(a,w*b)]
 ans.extend(rate((s[1]-s[2])*r,w*y) for r in [1,1+(func>0)])
 ans.extend(rate(ratio>np.log1p(.1),w*t) for t in [(y>0)&(b==0),(b>0)&(y==0)])
 return ans

def calc(pr,ratio,rank,func,y,b,w,m,groups,spl=None):
 sel=np.zeros((len(pr),len(y)))
 for j,_ in groups:
  ranks=[]
  for v in pr[:4]:
   _,ix=np.unique(v[j],return_inverse=True);cnt=np.bincount(ix,weights=m[j]);ranks.append((cnt.cumsum()-.5*cnt)[ix])
  for l,(a,c) in enumerate([(0,2),(1,2),(0,3),(1,3)]):sel[l,j]=alloc(ranks[a]+ranks[c],m[j])
  for l in range(4,len(pr)):sel[l,j]=alloc(pr[l,j],m[j])
 ans=[*(100*(sel[:4]@(m*(ratio==0)))/(sel[:4]@m))]
 for target in [y,b]:
  v=w*target;ans.extend(100*(sel[:4]@v)/v.sum())
 ans.extend(extra(pr,m,groups,ratio,func,rank,w,y,b))
 if spl is not None:
  for l,target in enumerate([b,spl]):
   v=w*target;ans.extend(100*(sel[4+5*l:9+5*l]@v)/v.sum())
 return ans
keys=['HRS','KHP','CNperson','CNhh','MX','SHARE']
data={k:pickle.load(open(root/(k+'.pkl'),'rb')) for k in keys}
def task(t):
 k,i,j=t
 res=run(k,i,j)
 return [[k,i,j,h,*a] for h,a in enumerate(res)]
if __name__=='__main__':
 jobs=[(k,i,j) for j in range(2001) for k in keys for i in range(5 if k=='SHARE' else 1)]
 with get_context('fork').Pool(6) as pool,open('out/paired.csv','w') as f:
  import csv
  cw=csv.writer(f);cw.writerow(['key','imp','draw','period']+[a+b for a in ['zero','bar','high'] for b in ['35','45','36','46']]+['BHshare','BHbar','BHhigh','equal','double','onlyBar','onlyHigh']+[a+b for a in ['std','spl'] for b in ['Income','Health','Base','Extended','HealthPay']])
  for i,r in enumerate(pool.imap(task,jobs)):
   cw.writerows(r)
   if i%50==0:f.flush()
