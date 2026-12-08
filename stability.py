from pathlib import Path
import pandas as pd,numpy as np,docx,sys
P=Path.cwd()
v=pd.read_csv(P/'source34.csv').groupby(['study','rule']).mean(numeric_only=True)
x=pd.read_csv(P/'source36.csv')
assert x.groupby(['study','part','rule','group','flag']).draw.nunique().eq(100).all()
z=x.groupby(['study','part','rule','group','flag']).mean(numeric_only=True)
z['ret']=100*z.shared/z.original
z['sel']=100*z.original/z.n
t=z.groupby(['study','group','flag','rule'])[['ret','sel']].mean().unstack()
w=t.xs(1,level='flag')-t.xs(0,level='flag')
out=[]
for s in ['KHP','SHARE','HRS','CNperson','CNhh','MX2012','MX2015','MX2018']:
 a,b=v.loc[s].values
 u=v.loc[s]
 vals=[u.across.iloc[0]*100,*list(u.overlap*100),*list(u.stable*100),*list(u.iloc[0][['gain19','gain20','gain21']])]
 for g,k in [('low','ret'),('limited','ret'),('zero','ret'),('zero','sel')]:vals.append(w.loc[(s,g),(k,4)]-w.loc[(s,g),(k,3)])
 out.append([s,*vals,*t.loc[(s,'zero',1),'ret'].values,*t.loc[(s,'zero',0),'ret'].values])
df=pd.DataFrame(out,columns='study shared retention3 retention4 stable3 stable4 gain19 gain20 gain21 low limited zero selection zero3 zero4 positive3 positive4'.split())
df.to_csv(P/'retention.csv',index=False)
