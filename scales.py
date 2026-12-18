from pathlib import Path
import sys
cn=sys.argv[1]=='CN'
src=Path(__file__).with_name('charls_source.py' if cn else 'eu_source.py').read_text().split('#START15#')[-1].split('a=[]\nfor i in idxs:')[0]
hold=[]
src=src.replace('  extra.append((d.ratio','  hold.append(d[["y","oop","country"]].assign(mid=d.country.map(med)))\n  extra.append((d.ratio')
exec(src)
orig=[z[-1][:,2].copy() for z in D]
rows=[]
if cn:
 wt=read('CHARLS2015r.zip','Weights',['HH_weight_ad1','INDV_weight_ad2']).reindex(net.index)
 print(wt.count(),len(net),v.householdID.nunique())
 for name in ['original',*wt.columns,'low','high']:
  ln=line
  mid=net.median()
  if name in ['low','high']:
   factor=.9 if name=='low' else 1.1;ln=max(2.15*conv*factor,1.15*conv*factor+.5*mid)
  elif name!='original':
   w=wt[name];o=net[w.gt(0)].sort_values();ww=w.loc[o.index];ln=max(2.15*conv,1.15*conv+.5*o.iloc[ww.cumsum().searchsorted(ww.sum()/2)])
   mid=o.iloc[ww.cumsum().searchsorted(ww.sum()/2)];print(name,len(o))
  print(name,mid,2*conv)
  b[:,2]=(q>0)&(q*daily>.4*(daily-ln))
  z=run((0,0));rows.append([name,ln,ok.sum(),b[ok,2].sum(),(b[ok,2]!=orig[0][ok]).sum(),*(z[2]-z[0])])
else:
 for scale in [1,.9,1.1]:
  for i,h in enumerate(hold):
   hh=h.reindex(data[i][2].index);ln=(1.15*scale+.5*hh.mid).clip(lower=2.15*scale)
   ok=D[i][2];b=D[i][-1];b[:,2]=(hh.oop>0)&(hh.oop>.4*(hh.y-ln))
   z=run((i,0));rows.append([i+1,scale,ok.sum(),b[ok,2].sum(),(b[ok,2]!=orig[i][ok]).sum(),*(z[2]-z[0])])
res=pd.DataFrame(rows,columns=['method_or_imp','line_or_scale','paired','high','changed','delta10','delta20','delta30'])
assert res.iloc[:len(D)].changed.sum()==0
print(res if cn else res.groupby('line_or_scale').mean().to_string())
res.to_csv(sys.argv[1]+'21.csv',index=False)
