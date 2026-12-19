import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import pandas as pd,numpy as np
from scenarios import L
from pathlib import Path
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9,'pdf.fonttype':42,'svg.fonttype':'none','axes.unicode_minus':True})
teal='#0E6B74';red='#B84A27';blue='#1F3B4D';grey='#59717F';line='#cddadc'
label=['USA','South Korea','SHARE','China, individual','China, household','Mexico 2012–15','Mexico 2015–18','Mexico 2018–21']
def rd(t):return pd.read_csv('out/'+t+'.csv')
r=rd('fixed').set_index('sample').loc[L]
a=rd('pathways').query('capacity==20').set_index('sample').loc[L]
e=rd('inference').set_index(['metric','sample'])
s=rd('scenarios').query('capacity==20').set_index(['rule','sample'])
def fmt(v,n=2):return f'{v:.{n}f}'.replace('-','−')
def prob(p):return '<0.0001' if p<.0001 else f'{p:.4f}' if p<.01 else f'{p:.3f}'
def txt(x,y,t,c=blue,sz=9,b=False,ha='left'):
 F.text(x,y,t,color=c,fontsize=sz,fontweight='bold' if b else 'normal',ha=ha,va='center')
def title(x,y,letter,t):
 txt(x,y,letter,teal,12,True);txt(x+.029,y,t,blue,10.3,True)
def grid(x,y,w,h,lim,ticks,n=8,lab=False,split=True):
 ax=F.add_axes([x,y,w,h]);ax.set(xlim=lim,ylim=(n-.5,-.5),xticks=ticks,yticks=range(n))
 ax.set_yticklabels(label if lab else ['']*n)
 ax.tick_params(length=0,pad=5,labelsize=8.5,colors=blue)
 for j in ax.spines:ax.spines[j].set_visible(False)
 ax.grid(axis='x',c='#e0e9eb',lw=.6);ax.set_axisbelow(True)
 if split:
  for i in [2.5,4.5]:ax.axhline(i,color=line,lw=.8)
 ax.axvline(0,c=grey,lw=.8)
 return ax
def save(n):
 Path('art').mkdir(exist_ok=True)
 for f in ['pdf','png','svg']: F.savefig('art/'+n+'.'+f,dpi=450,facecolor='white')
 F.savefig('art/'+n+'_view.png',dpi=105);plt.close(F)
F=plt.figure(figsize=(9,7.25))
title(.012,.965,'a','Change in retention (pp)')
title(.545,.965,'b','Share of places with no prior payments (%)')
txt(.016,.915,'Higher-need adults',grey,8.7,True)
for x,k,col,m in [(.218,'Zero',red,'●'),(.354,'Positive',teal,'■')]:
 txt(x,.915,m,col,10);txt(x+.019,.915,k+' payments',blue,8.2)
y,h=.565,.317
g=grid(.18,y,.322,h,(-28,2),[-25,-20,-15,-10,-5,0],lab=True)
for i,l in enumerate(L):
 v,u=r.loc[l,['chgZ','chgP']]
 g.plot([v,u],[i,i],c='#9bb0b7',lw=2)
 for k,m,col in [(v,'o',red),(u,'s',teal)]:g.plot(k,i,marker=m,c=col,ms=6.6,mec='white',mew=.65)
for j,(key,tx) in enumerate(zip(['35','45','36','46'],['Neither','Barrier only','High only','Both'])):
 x=.595+j*.114
 txt(x,.914,tx,blue,8.2,True,'center')
 for i,l in enumerate(L):
  v=a.loc[l,key];yy=y+h*(1-(i+.5)/8)
  col=teal if j<2 else red
  F.add_artist(plt.Rectangle((x-.054,yy-.018),.108,.036,transform=F.transFigure,color=col,alpha=.03+.22*v/42,lw=0))
  txt(x,yy,fmt(v),blue if v else red,8.8,v==0,'center')
txt(.34,.495,'Extended minus basic cost-barrier model',grey,8.4,False,'center')
txt(.765,.495,'Models that include payment history',grey,8.4,False,'center')
title(.012,.438,'c','Change in zero-payment share when payment history enters one model only')
txt(.183,.389,'← Fewer places with history in the high-spending model',teal,8.5,True)
txt(.736,.389,'Difference (95% CI)',blue,8.6,True,'center');txt(.936,.389,'Holm P',blue,8.6,True,'center')
y,h=.088,.276
g=grid(.18,y,.432,h,(-78,23),[-60,-45,-30,-15,0,15],lab=True)
for i,l in enumerate(L):
 o=e.loc['path',l];col=teal if o.holm12<.05 else grey
 g.errorbar(o.estimate,i,xerr=[[o.estimate-o.lo],[o.hi-o.estimate]],color=col,fmt='D',ms=6,capsize=3,lw=1.5,mec='white',mew=.7)
 yy=y+h*(1-(i+.5)/8)
 txt(.74,yy,f'{fmt(o.estimate)} ({fmt(o.lo)} to {fmt(o.hi)})',blue,8.45,o.holm12<.05,'center');txt(.936,yy,prob(o.holm12),col,8.6,True,'center')
txt(.405,.022,'High-spending model only minus cost-barrier model only (pp)',grey,8.6,False,'center')
save('Fig4')
F=plt.figure(figsize=(9,4.8))
for j,(k,tx) in enumerate([('income','Gain from income rank'),('payments','Gain from payment history')]):
 x=.018+.49*j;title(x,.937,'ab'[j],tx)
 t=rd('diagnostics').pivot(index='sample',columns='metric',values='estimate')
 g=grid(x+.122,.58,.315,.235,(-1,18),[0,5,10,15],2,False,False)
 for i,l in enumerate(L[:2]):
  txt(x,.58+.235*(1-(i+.5)/2),label[i],blue,9,True)
  for pre,dy,col,m in [('std',-.16,teal,'o'),('spl',.16,red,'s')]:
   v=t.loc[l,pre+('addIncome' if j==0 else 'addPay')]
   g.plot([0,v],[i+dy]*2,c=col,lw=2);g.plot(v,i+dy,m,c=col,ms=6)
   g.text(v+.65,i+dy,fmt(v),color=col,va='center',fontsize=8.4)
txt(.18,.465,'●  Spending above 10% of income',teal,9,True);txt(.53,.465,'■  Poverty-based definition',red,9,True)
title(.018,.365,'c','Change in gain under the poverty-based definition (pp)')
g=grid(.255,.092,.383,.213,(-23,18),[-20,-10,0,10],4,False,False)
for i,(k,l) in enumerate([(k,l) for k in ('income','payments') for l in L[:2]]):
 v=e.loc[k,l];yy=.092+.213*(1-(i+.5)/4);col=teal if i<2 else red
 txt(.018,yy,label[i//1%2]+'  /  '+('Income' if i<2 else 'Payments'),blue,8.7)
 g.errorbar(v.estimate,i,xerr=v.hi-v.estimate,fmt='D',ms=5,color=col,capsize=3,lw=1.5)
 txt(.655,yy,f'{fmt(v.estimate)} ({fmt(v.lo)} to {fmt(v.hi)})',blue,8.4);txt(.914,yy,prob(v.holm12),blue,8.4,True)
txt(.655,.345,'Difference (95% CI)',blue,8.5,True);txt(.91,.345,'Holm P',blue,8.5,True)
save('FigS6')
F=plt.figure(figsize=(9,4.65))
for j,(k,tx) in enumerate([('places','Zero-payment share'),('barrier','Cost-barrier coverage'),('high','High-spending coverage')]):
 x=.18+.276*j;title(x-.019,.926,'abc'[j],tx)
 lim=[40,50,30][j]
 g=grid(x,.165,.244,.66,(-lim,lim),[-lim,-lim/2,0,lim/2,lim],lab=not j)
 for i,l in enumerate(L):
  o=e.loc[k,l];co=[blue,teal,red][j]
  g.errorbar(o.estimate,i,xerr=o.hi-o.estimate,fmt='o',color=co,lw=1.4,capsize=3)
  if max(-o.lo,o.hi)>lim:print('axis',k,l,o.lo,o.hi)
txt(.57,.045,'Separate quotas minus equal-rank averaging (percentage points)',blue,9,False,'center')
save('FigS7')
