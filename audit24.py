from pathlib import Path
s=Path(__file__).with_name('charls_source.py').read_text().split('#START15#')[-1].split(' d=a[a.agey')[0]
exec(s+"""
 if w==2:
  a['personal']=a.oop+12*med.sum(axis=1,min_count=3)+dent
  base=a.copy()
""")
cols='hh3itot r3itearn s3itearn hh3icap r3ipen s3ipen hh3igxfr r3iothr s3iothr hh3iothhh hh3itsemp hh3irent'.split()
with zipfile.ZipFile('H_CHARLS_D_Data.zip') as z:
 raw=pd.read_stata(io.BytesIO(z.read('H_CHARLS_D_Data.dta')),columns=['ID']+cols,convert_categoricals=False,convert_missing=True).set_index('ID')
base=base[base.agey.between(60,120)&base.srh.between(1,5)&base.ragender.isin([1,2])&base.inc.gt(0)&base['size'].gt(0)&base.cost.eq(False)].dropna(subset=['adl','hosp1y'])
f='CHARLS2015r.zip'
with zipfile.ZipFile(f) as z:
 def load(n):
  obj=io.BytesIO(z.read(n+'.dta'));lab=pd.io.stata.StataReader(obj).variable_labels();obj.seek(0);return pd.read_stata(obj,convert_categoricals=False).set_index('ID'),lab
 w,l=load('Work_Retirement_and_Pension');h,lh=load('Household_Income')
rr=read('H_CHARLS_D_Data.zip','H_CHARLS_D_Data',['r3itsemp','s3itsemp','s3id','r3ipubpen','r3ipena','r3ipen','r3mstat'])
vars=['fn002_w3','fn030_w2','fn079_w2_1','fn080_w2','fn056_w2_1','fn043_w2','fn083_w2','fn097_w2','fn069_w3']+[k for k in w if k.startswith('fn057_w3s')]
flags=['fn002_w3','fn030_w2','fn057_w3s4','fn058_w2_1_','fn058_w2_2_','fn058_w2_3_','fn079_w2_1','fn079_w2_3','fn080_w2','fn056_w2_1','fn043_w2','fn083_w2']
p=w[flags].copy();p.columns=['gov','supp','none','rural','res','city','land','landp','old','life','comm','other']
old=read('CHARLS2013_Dataset.zip','Work_Retirement_and_Pension',['fn058_w2_1_','fn068_w2_1_']).reindex(w.index)
r=read('H_CHARLS_D_Data.zip','H_CHARLS_D_Data',cols+['r3itsemp','s3itsemp','s3id']).reindex(a.index)
s=r.s3id.where(r.s3id.str.len()!=11,r.s3id.str[:9]+'0'+r.s3id.str[9:])
recip=s.reindex(s).set_axis(r.index).eq(r.index.to_series())&a.householdID.reindex(s).set_axis(r.index).eq(a.householdID)
s=s.where(recip)
print('spouse match',s.isin(r.index).sum(),r.s3ipen.notna().sum())
def spouse(z):return z.reindex(s).set_axis(r.index)
def stats(mask,pred,actual):
 z=mask&actual.notna();print('validation',z.sum(),np.isclose(pred[z],actual[z],atol=.01,rtol=0).sum(), 'missing', (mask&actual.isna()).sum())
no=p.gov.eq(3)&p.supp.eq(3)&(p.land.eq(2)|(p.land.eq(1)&p.landp.eq(3)))&p.old.eq(2)&p.life.eq(2)&p.comm.eq(3)&p.other.eq(3)
zero=no&p.none.eq(4)&p[['rural','res','city']].isna().all(axis=1)&w[['fn057_w3s1','fn057_w3s2','fn057_w3s3']].isna().all(axis=1)
cash=w.fn068_w2_1_
rec=no&p.rural.eq(2)&w.fn057_w3s1.eq(1)&w[['fn057_w3s2','fn057_w3s3','fn057_w3s4']].isna().all(axis=1)&p[['res','city']].isna().all(axis=1)&cash.gt(0)
prior=old.fn058_w2_1_.eq(2)&old.fn068_w2_1_.gt(0)
yr=w.fn067_w2_1_1_
conflict=w.filter(regex='^fn(002_w2s|003_|005_|041_|042_|079_w2_1[01]|081_|082_|055_|056_w2$|095_|096_)').notna().any(axis=1)
zero=zero&w.fn069_w3.isin([3,4,5])&~conflict&~w.filter(regex='^fn06[78]_w2').notna().any(axis=1)
rec=rec&~conflict
pred=cash.where(rec)*12;pred[zero]=0
for m0 in [zero,rec&prior,rec&yr.lt(2014),rec&prior&yr.isna()]:stats(m0,pred,r.r3ipen.reindex(w.index))
print('individual raw',w[['fh009','fh019']].apply(lambda x:x.value_counts()).to_string())
print('household unique',h.householdID.is_unique)
gc=a.householdID.map(h.groupby('householdID').gc001.first())
nojob=gc.eq(2)
for k in ['r3itsemp','s3itsemp','hh3itsemp']:
 print(k,r.loc[nojob,k].notna().sum(),r.loc[nojob,k].fillna(0).ne(0).sum())
def clean(k):return r[k].mask(raw[k].astype(str).eq('.u').reindex(r.index),0)
parts=pd.DataFrame({k:clean(k) for k in cols[1:10]})
total=parts.sum(axis=1,min_count=9)
stats(total.notna(),total,r.hh3itot)
cap=pd.DataFrame({k:clean(k) if k in raw else r[k] for k in ['r3itsemp','s3itsemp','hh3itsemp','hh3irent']})
cap.loc[raw.s3ipen.astype(str).reindex(r.index).eq('.u'),'s3itsemp']=0
stats(cap.notna().all(axis=1),cap.sum(axis=1),r.hh3icap)
sums=[];fits=[];cache={}
def detail(name,mask):
 known=mask&r.r3ipen.reindex(w.index).notna()
 print(name,known.sum(),np.isclose(pred[known],r.r3ipen.reindex(w.index)[known],atol=.01,rtol=0).sum())
detail('zero',zero);detail('started',rec&yr.between(1900,2013));detail('prior',rec&prior&(yr.isna()|yr.lt(2014)))
print('spousal crosscheck',((spouse(r.r3ipen)-r.s3ipen).abs()>.01).sum())
for tag,mask in [('strict',zero),('dated',zero|(rec&yr.between(1900,2013))),('prior',zero|(rec&(yr.between(1900,2013)|(prior&yr.isna())))),('annualised',zero|(rec&(yr.isna()|yr.between(1900,2013))))]:
 val=pred.where(mask).reindex(r.index)
 val=val.where(rr.r3ipena.reindex(r.index).fillna(0).eq(0))
 pp=parts.copy()
 pp.r3ipen=pp.r3ipen.fillna(val);pp.s3ipen=pp.s3ipen.fillna(spouse(val))
 new=pp.sum(axis=1,min_count=9).where(r.hh3itot.isna())
 only=parts.isna().sum(axis=1).eq(1)
 new=new.where(only)
 for col in ['expanded','personal']:
  u=a.reindex(base.dropna(subset=[col]).index);ids=u.index;z=new.reindex(ids);persons=a.oop+12*med.sum(axis=1,min_count=3)+dent
  if col=='expanded':
   gg=persons.groupby(a.householdID);amount=gg.transform('sum').where(gg.transform('count').eq(a['size'])&gg.transform('size').eq(a['size']))
   comb=r.hh3itot.fillna(new);g=comb.groupby(a.householdID);amount=amount.where(g.transform('nunique').eq(1)&g.transform('count').eq(a['size']))
  else:amount=persons
  yes=z.gt(0)&amount.reindex(ids).notna()&u.cost.notna()
  sums.append([tag,col,z.count(),z.gt(0).sum(),yes.sum(),u.cost[yes].sum(),(amount.reindex(ids)[yes]>.1*z[yes]).sum(),u.householdID[yes].nunique()])
  if tag=='strict':
   src=Path(__file__).with_name('charls_source.py').read_text().split('#START15#')[-1].split('counts=[]')[0]
   if col=='personal':
    src=src.replace(' d=a[a.agey',""" a['expanded']=(a.oop+12*med.sum(axis=1,min_count=3)+dent)/a.inc.where(a.inc.gt(0))
 a['ratio']=a.oop/a.inc.where(a.inc.gt(0))
 d=a[a.agey""").replace("d=d.dropna(subset=['drug','dental']).copy()","d=d.dropna(subset=['expanded']).copy()").replace('457 and y[ok].sum()==23','1423 and y[ok].sum()==70')
   ns={};exec(src,ns);assert ns['d'].index.equals(ids)
   diag=ns['D'][0];orig=diag[2].copy();flags=diag[-1][:,0].copy()
   refit=ns['run']((0,0))[0];assert abs(refit[1]-(4.01345521 if col=='expanded' else 4.49126633))<1e-6
   fits.append([col,'original',orig.sum(),*refit])
   cache[col]=(ns,diag,orig,flags)
  ns,diag,orig,flags=cache[col]
  assert not (orig&yes.values).any()
  diag[2][:]=orig|yes.values;diag[-1][:,0]=flags|(yes&(amount.reindex(ids)>.1*z)).values
  fits.append([col,tag,diag[2].sum(),*ns['run']((0,0))[0]])
out=pd.DataFrame(sums,columns='rule sample reconstructed positive added_pairs added_barriers added_high units'.split());print(out.to_string());out.to_csv('results24.csv',index=False)
gaps=pd.DataFrame(fits,columns='sample rule n gap10 gap20 gap30'.split());print(gaps);gaps.to_csv('gaps24.csv',index=False)
caprows=[]
for col in ['expanded','personal']:
 u=a.reindex(base.dropna(subset=[col]).index);idx=u.index[u.inc.isna()&u.householdID.notna()]
 ix=parts.loc[idx];ii=ix.index[ix.isna().sum(axis=1).eq(1)&ix.hh3icap.isna()]
 c=cap.loc[ii];js=c.r3itsemp.isna()|c.s3itsemp.isna()
 for role in ['r','s']:
  iw=ii[c[role+'3itsemp'].isna()];who=iw if role=='r' else s.loc[iw];ww=w.reindex(who)
  print(col,role,len(iw),'observed net',ww[['fh010','fh020']].notna().any(axis=1).sum(),'shared',ww[['fh009','fh019']].eq(1).any(axis=1).sum())
 caprows.append([col,len(ii),js.sum(),c.hh3itsemp.isna().sum(),c.hh3irent.isna().sum(),nojob.reindex(ii).sum()])
pd.DataFrame(caprows,columns='sample only_capital person_or_spouse_business household_business rent GC001_no'.split()).to_csv('capital24.csv',index=False)
