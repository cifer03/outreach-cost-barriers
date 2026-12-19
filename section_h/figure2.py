"""Plot the Table 3 estimates. Run in a private directory with contrast13.csv."""
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from pathlib import Path
plt.rcParams.update({'font.family':'DejaVu Sans','pdf.fonttype':42,'svg.fonttype':'none'})
t=pd.read_csv("contrast13.csv")
t.holm=t.holm.replace({"<0.0001":0}).astype(float)
assert len(t)==8 and t.label.is_unique
b='#1F3B4D';g='#0E6B74';r='#B84A27';sl='#516B7B'
f=plt.figure(figsize=(10.5,4.86))
def text(x,y,s,sz=9,c=b,bold=False,h='left',**kw):
 f.text(x,y,s,color=c,ha=h,va='center',fontsize=sz,fontweight='bold' if bold else 'normal',**kw)
for x,l,title in [(.02,'a','Coverage gain from adding spending history'),(.44,'b','Difference in gains with simultaneous 95% intervals')]:
 text(x,.95,l,10,'white',True,'center',bbox=dict(boxstyle='round,pad=.23',fc=b,ec='none'))
 text(x+.021,.95,title,10.8,b,True)
def ax(x,lim,ticks,name):
 a=f.add_axes([x,.19,.267,.655])
 a.set(xlim=lim,ylim=(7.5,-.5),yticks=[],xticks=ticks)
 a.spines[['left','top','right']].set_visible(False);a.spines['bottom'].set_color(sl)
 a.tick_params(length=0,labelsize=9,colors=b,pad=5)
 a.set_xlabel(name,fontsize=9,color=b,labelpad=6,weight='bold')
 for k in ticks:a.axvline(k,lw=.65 if k else 1,c='#DFE7E9' if k else b,zorder=0)
 return a
a=ax(.132,(-7,17),[-5,0,5,10,15],'Coverage gain (percentage points)')
d=ax(.43,(-22,30),[-20,-10,0,10,20,30],'Difference (percentage points)')
d.axvspan(-22,0,color=g,alpha=.05,lw=0);d.axvspan(0,30,color=r,alpha=.05,lw=0)
for x,s,c in [(.13,'← Lower coverage',g),(.277,'Higher coverage →',r),(.426,'← Favours barriers',g),(.553,'Favours high spending →',r)]:text(x,.884,s,8.25,c)
text(.714,.884,'Estimate (95% CI)',9,b,True);text(.988,.884,'Holm P',9,b,True,'right')
for k in [3,5]:
 y=.845-k*.655/8
 f.add_artist(Line2D([.126,.991],[y,y],transform=f.transFigure,lw=.7,c='#B6CBCD'))
for i,v in t.iterrows():
 y=.845-(i+.5)*.655/8;sig=v.holm<.05;co=b if sig else sl
 text(.122,y,v.label,8.7,b,sig,'right')
 a.plot([v.access,v.high],[i,i],c='#87999C',lw=1.6)
 for u,m,c in [(v.access,'o',g),(v.high,'s',r)]:a.plot(u,i,marker=m,ms=7,mec='white',mew=.8,c=c)
 d.errorbar(v.estimate,i,xerr=[[v.estimate-v.lower],[v.upper-v.estimate]],fmt='D',ms=5,lw=1.45,capsize=3,color=co)
 text(.714,y,f'{v.estimate:+.2f} ({v.lower:.2f} to {v.upper:.2f})'.replace('-','−'),8.6,b,sig)
 p='<0.0001' if v.holm<.0001 else f'{v.holm:.4f}' if v.holm<.01 else f'{v.holm:.3f}'
 text(.988,y,p,8.7,b,sig,'right')
for x,m,c,n in [(.105,'o',g,'Cost barriers (S4 − S3)'),(.345,'s',r,'High spending (S6 − S5)'),(.61,'D',b,'Difference in gains (S6 − S5) − (S4 − S3)')]:
 f.add_artist(Line2D([x],[.041],marker=m,c=c,ms=6,transform=f.transFigure))
 text(x+.011,.041,n,8.6,b,True)
for ext in ['png','pdf','svg']:f.savefig('Fig2.'+ext,dpi=500)
