from pathlib import Path
import numpy as np,pandas as pd,multiprocessing as mp
rows=[];counts=[]
def one(seed):
 v=[]
 for i in range(4):
  try:v.append(ns['run']((i,seed))[0])
  except (AssertionError,np.linalg.LinAlgError):v.append(np.full(3,np.nan))
 return np.array(v)
for unit in ['household','individual']:
 src=Path(__file__).with_name('charls_source.py').read_text().split('#START15#')[-1].split('counts=[]')[0]
 if unit=='individual':
  src=src.replace(' d=a[a.agey',""" a['expanded']=(a.oop+12*med.sum(axis=1,min_count=3)+dent)/a.inc.where(a.inc.gt(0))
 a['ratio']=a.oop/a.inc.where(a.inc.gt(0))
 d=a[a.agey""").replace("d=d.dropna(subset=['drug','dental']).copy()","d=d.dropna(subset=['expanded']).copy()").replace('457 and y[ok].sum()==23','1423 and y[ok].sum()==70')
 src=src.replace('(8,3,n)','(4,3,n)').replace('(8,n)','(4,n)').replace('range(8)','range(4)').replace('for l,event in enumerate([y,*b.T])','for l,event in enumerate([y,b[:,0]])')
 ns={};exec(src,ns)
 a,d=ns['a'],ns['d'];p=a.oop+12*ns['med'].sum(axis=1,min_count=3)+ns['dent']
 if unit=='household':
  g=p.groupby(a.householdID);p=g.transform('sum').where(g.transform('count').eq(a['size'])&g.transform('size').eq(a['size']))
 c=ns['read']('H_CHARLS_D_Data.zip','H_CHARLS_D_Data',['hh3ctot']).hh3ctot
 i0=(p/a.inc.where(a.inc.gt(0))).reindex(d.index);c0=(p/c.where(c.gt(0))).reindex(d.index)
 A=i0.notna()&d.out.notna();B=c0.notna()&d.out.notna();M=A&B
 o=ns['D'][0];assert np.array_equal(o[2],A)
 ns['D']=[]
 for mask,z in [(A,i0),(M,i0),(M,c0),(B,c0)]:
  ns['D'].append((*o[:2],mask.values,*o[3:-1],z.gt(.1).values[:,None]))
 for name,mask in [('income_only',A&~B),('both',M),('consumption_only',B&~A),('neither',~(A|B))]:
  counts.append([unit,name,mask.sum(),d.out[mask].eq(True).sum(),(M&mask&i0.gt(.1)&c0.le(.1)).sum(),(M&mask&c0.gt(.1)&i0.le(.1)).sum()])
 print(unit,counts[-4:],one(0),flush=True)
 assert abs(one(0)[0,1]-(4.01345521 if unit=='household' else 4.49126633))<1e-6
 with mp.get_context('fork').Pool(7) as pool:arr=np.array(pool.map(one,range(1001),chunksize=10))
 vals=list(arr.transpose(1,0,2));v,w,x,y=vals
 for label,z in zip(['income','matched_income','matched_consumption','consumption','restrict','denominator','expand','net_sample','total'],vals+[w-v,x-w,y-x,w-v+y-x,y-v]):
  for j in range(3):
   b=z[1:,j];rows.append([unit,label,10*(j+1),z[0,j],*np.nanpercentile(b,[2.5,97.5]),np.isfinite(b).sum()])
 pd.DataFrame(rows,columns='unit step capacity estimate lo hi valid'.split()).to_csv('effects25.csv',index=False)
 pd.DataFrame(counts,columns='unit group n known_barriers high_to_low low_to_high'.split()).to_csv('overlap25.csv',index=False)
