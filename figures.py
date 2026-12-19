from pathlib import Path
import numpy as np,pandas as pd,matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle
P=Path.cwd()
plt.rcParams.update({'font.family':'DejaVu Sans','pdf.fonttype':42,'svg.fonttype':'none','axes.unicode_minus':True})
ink='#152F48';grey='#425C70';blue='#006E79';red='#B34323';grid='#D7E2E5'
d=pd.read_csv(P/'contrast13.csv') if (P/'contrast13.csv').exists() else None
source = P/'FigS2_56.csv'
r=pd.read_csv(source if source.exists() else P/'Figure2_56.csv')
labs=list(r.setting.unique())
if d is not None:
 d['label']=d.label.replace({'United States':'USA','Europe':'SHARE'})
 if not d.label.is_unique or set(d.label)!=set(labs):
  raise ValueError('Main Fig. 2 requires one row per setting in supplementary Fig. S2')
 d=d.set_index('label').loc[labs].reset_index()
def txt(x,y,s,size=7.5,c=ink,b=False,h='left'):
 f.text(x,y,s,fontsize=size,color=c,weight='bold' if b else 'normal',va='center',ha=h)
def line(x,X,y,Y,c=grid,lw=.5,z=-1):
 f.add_artist(Line2D([x,X],[y,Y],color=c,lw=lw,transform=f.transFigure,zorder=z))
def panel(x,w,limits,ticks):
 a=f.add_axes([x,.173,w,.65]);a.set(xlim=limits,ylim=(7.5,-.5),xticks=ticks,yticks=[]);a.patch.set_alpha(0);a.spines[:].set_visible(False)
 a.tick_params(length=0,labelsize=7.1,colors=grey,pad=5)
 for t in ticks:a.axvline(t,color=grey if not t else grid,lw=.8 if not t else .4,zorder=0)
 return a
def val(v):return f'{v:+.1f}'.replace('-','−')
def mark(a,x,y,m,c):a.plot(x,y,m,ms=5.2,mec='white',mew=.55,color=c,zorder=4)
for n in ([1,2] if d is not None else [2]):
 f=plt.figure(figsize=(7.1,4.31 if n==1 else 4.63))
 if n==2:f.add_artist(Rectangle((.465,.113),.262,.795,transform=f.transFigure,color='#EAF3F4',lw=0,zorder=-4))
 txt(.012,.96,'Adding spending history at 20% capacity' if n==1 else 'Switching the prediction target from cost barriers to high spending',9.7,ink,True)
 line(.01,.99,.918,.918,ink,1)
 for j,s in enumerate(labs):
  y=.823-(j+.5)*.65/8
  txt(.012,y,s,7.35)
  line(.01,.99,y-.65/16,y-.65/16,grey if j in [2,4,7] else grid,.55 if j in [2,4,7] else .35)
 if n==1:
  txt(.012,.89,'Setting',7.7,ink,True);txt(.218,.89,'A   Coverage change',7.8,ink,True);txt(.527,.89,'B   Difference in changes',7.8,ink,True);txt(.988,.89,'Estimate (95% CI)',7.3,ink,True,'right')
  txt(.222,.846,'← Lower coverage      Higher coverage →',6.3,grey)
  txt(.514,.846,'← Cost barriers     High spending →',6.45,grey)
  a=panel(.222,.262,(-7,17),[-5,0,5,10,15]);b=panel(.518,.228,(-22,32),[-20,-10,0,10,20,30])
  for j,t in enumerate(d.itertuples()):
   a.plot([t.access,t.high],[j+.12,j-.12],color='#8099A3',lw=1.8)
   mark(a,t.high,j-.12,'o',blue);mark(a,t.access,j+.12,'D',red)
   b.errorbar(t.estimate,j,xerr=[[t.estimate-t.lower],[t.upper-t.estimate]],fmt='s',color=ink,ms=4.2,lw=1.15,capsize=2)
   txt(.988,.823-(j+.5)*.65/8,f'{t.estimate:+.2f} ({t.lower:.2f} to {t.upper:.2f})'.replace('-','−'),7,ink,j<2,'right')
 else:
  txt(.012,.89,'Outreach capacity',7.6,ink,True)
  for k,cap in enumerate([10,20,30]):
   x=.218+k*.259
   txt(x+.119,.89,f'{cap}%',8.6,ink,True,'center')
   txt(x+.119,.845,'← S4 higher      S6 higher →',6.6,grey,False,'center')
   a=panel(x,.238,(-44,44),[-40,-20,0,20,40])
   for j,s in enumerate(labs):
    for o,m,c,dy in [('burden','o',blue,-.17),('barrier','D',red,.17)]:
     z,=r[(r.setting==s)&(r.capacity==cap)&(r.outcome==o)].itertuples()
     assert -44<z.lower<=z.change<=z.upper<44
     a.plot([z.lower,z.upper],[j+dy]*2,color=c,lw=1.1);mark(a,z.change,j+dy,m,c)
 txt(.012,.086,'●  High spending',7.6,blue,True);txt(.23,.086,'◆  Cost barrier',7.6,red,True)
 txt(.988,.086,'Change in coverage (percentage points)',7.5,grey,False,'right')
 txt(.012,.032,'Panel B subtracts the change for cost barriers from that for high spending. CIs are simultaneous across eight comparisons.' if n==1 else 'Positive values favour the high-spending model (S6). Negative values favour the cost-barrier model (S4). Lines show pointwise 95% CIs.',6.75,grey)
 for ext in ['png','svg','pdf']:f.savefig(P/(("Fig2_core" if n==1 else "FigS2")+'.'+ext),dpi=600)
 plt.close(f)
if not (P/'retention.csv').exists():raise SystemExit(0)
g=pd.read_csv(P/'retention.csv').set_index('study',verify_integrity=True).loc[['HRS','KHP','SHARE','CNperson','CNhh','MX2012','MX2015','MX2018']].reset_index()
f=plt.figure(figsize=(7.1,4.6))
txt(.012,.969,'Who stays on the outreach list after the model is refitted?',10,ink,True)
txt(.012,.925,'In all eight comparisons, mean retention fell more among older adults with no prior payments.',7.7,grey)
line(.01,.99,.902,.902,ink,1)
txt(.012,.87,'Setting',7.7,ink,True)
for i,s in enumerate(labs):
 y=.823-(i+.5)*.65/8
 txt(.012,y,s,7.3)
 line(.01,.99,y-.65/16,y-.65/16,grey if i in [2,4,7] else grid,.5)
for x,k,title in [(.225,'zero','A   No prior payments'),(.62,'positive','B   Positive prior payments')]:
 txt(x,.87,title,8.3,ink,True)
 a=panel(x,.25,(50,100),[50,60,70,80,90,100])
 txt(x+.36,.87,'Change (pp)',6.8,grey,True,'right')
 for j,(_,q) in enumerate(g.iterrows()):
  v,u=q[k+'3'],q[k+'4']
  a.plot([u,v],[j,j],lw=2.7,color='#97ACB9')
  if v-u>4:
   a.annotate('',xy=(u+1.1,j),xytext=(v-1,j),arrowprops=dict(arrowstyle='-|>',mutation_scale=11,color=grey,lw=.85,shrinkA=0,shrinkB=0))
  a.plot(v,j,'o',mec=ink,mfc='white',mew=1.1,ms=5.5)
  a.plot(u,j,'D',mec='white',mew=.45,ms=4.5,color='#A23755')
  txt(x+.36,.823-(j+.5)*.65/8,val(u-v),7.7,ink,True,'right')
txt(.012,.084,'○  Without spending history (S3)',7.5,ink,True)
txt(.43,.084,'◆  With spending history (S4)',7.5,'#A23755',True)
txt(.99,.084,'Retention (%)',7.5,grey,False,'right')
txt(.012,.03,'Mean share of original places retained across 100 cluster bootstrap refits at 20% capacity. Changes are in percentage points (S4 minus S3).',6.7,grey)
for ext in ['png','svg','pdf']:f.savefig(P/f'FigS5.{ext}',dpi=600)
