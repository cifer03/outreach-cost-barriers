"""Prepare Table S24 and the 200-refit precursor to Table S36.
Use section_h/run.sh for the final 2000-refit Table S36.
Run python reproduce_S24_S36.py in a NEW private working directory, using
the full path to this script in the repository. It creates B/ and two
Windows launchers. See B/README.md for inputs. Run both MHAS launchers
in order on the authorised Windows data host, then place MX_B1000.zip in
the working directory before running bash B/run.sh on Linux. No survey
records or output files should be added to the public repository.
"""
from pathlib import Path

root = Path(__file__).resolve().parent
dest = Path('B')
if any(Path(f).exists() for f in ['MX_B.cmd','MX_B1000.cmd','B']):
    raise SystemExit('Use a fresh working directory.')
dest.mkdir()
for cohort in ('HRS','KHP','SHARE','CNperson','CNhh','MX'):
    source = (root / (cohort + '.py')).read_text(encoding='utf8')
    (dest / (cohort + '.py')).write_text(source, encoding='utf8')

Path('B/README.md').write_text(r"""# Exploratory analyses at 20% capacity
Replication package. No participant-level records. No manuscript results are replaced. The received data licences govern subsequent use. Keep local caches private.

## Running from a clean, private working directory on Linux
Use Python 3.12, packages in B/requirements.txt, and the authorised inputs below. Run bash B/run.sh from the parent directory. Use only your own freshly generated pickle caches. Clean up *.tmp (contain participant-level arrays) and RAND extracts in review/ after verifying results. Do not share these. Each cohort can be run separately with bash B/run.sh HRS, etc. The original source modules are used through prep.py and analyse.py or stable.py, not as stand-alone scripts. KHP.py assigns the family folds before applying the complete-predictor restriction. Code in this package assumes Linux fork.

- HRS: randhrs1992_2022v2_STATA.zip, h18sta.zip and h20sta.zip.
- KHP: KHP+2020_sas.zip through KHP+2024_sas.zip. Construct linked-family folds first. Then remove the incomplete baseline record and its matching index while keeping the original fold assignments. Expect 5241, 5041 and 5021 validation records.
- SHARE: one sharew5_rel9*stata.zip and one sharew6_rel9*stata.zip, five imputations.
- CNperson and CNhh: H_CHARLS_D_Data.zip, CHARLS2013_Dataset.zip and CHARLS2015r.zip.
- MHAS: run MX_B.cmd separately in the Windows directory of the extracted MHAS files. Place MX_B_results.zip next to the generated CSV files and rerun python B/report.py. It uses the original cohort-specific standardisation, family folds and training interval. The initial MHAS results are included. To extend locally, run MX_B1000.cmd next to MX_B_results.zip. Supply MX_B1000.zip to report.py for automatic replacement.

## Model comparison
Add baseline age (linear, centred at 70 years per decade) and recorded sex (female indicator) to each of S3–S6. In Mexico use the existing training-fold standardisation for age and binary sex. Hold baseline eligibility, capacity, outcomes, folds and observation model specification fixed across paired rules. At each cluster bootstrap draw (1000 USA and Korea, 400 per China analysis, 200 per SHARE imputation and 1000 per Mexico interval), refit weights and outcome models and rebuild lists using multiplicities. Draw zero is the original sample. HRS uses family clusters, KHP connected household–person groups across intervals, SHARE households within country and China communities. Chinese model draws preserve the archived RNG offset. In KHP average the three interval contrasts within each draw. In SHARE pool five point estimates and combine within-imputation bootstrap variances with between-imputation variance via Rubin's rules. All new CIs are exploratory pointwise 95% Wald intervals. Use paired changes to assess sensitivity, not independent CI overlap. They do not replace multiplicity-adjusted Table 3. With 200 draws, endpoints are approximate.

age_sex.csv: high and bar are percentage-point changes after including spending history for high spending and barriers. gap = high minus bar. 0 = original predictors. 1 = augmented predictors. paired_change = gap1 minus gap0. lo and hi are CI endpoints. *_B.csv has one row per part and draw, a–d are S3/S4 barrier then S5/S6 high-spending coverage, e–h the corresponding augmented coverage. Only these columns enter the model analysis.

## List stability
For the final Table S36 use section_h/run.sh and out/fixed.csv. The following describes the earlier 200-refit check. As for Table S35, keep the candidate pool, original income ranks and number of places fixed within each allocation group. Refit the original S3 and S4 using 200 cluster draws (200 in Mexico). Do not use the age–sex models for this distinct question. Allocate across all eligible people, then examine subgroups. Higher need is a proxy defined at baseline by functional limitation OR fair/poor self-rated health (the two least favourable response categories). These variables already enter S3 and S4, so results are descriptive and dependent on the original comparisons. No causal interpretation or test of discrimination is warranted.

higher_need.csv: zero = all with zero prior payments, zh and ph = higher-need proxy with zero and positive prior payments. n = eligible records, b3 and b4 = original allocated places. Suffixes 3 and 4 give mean retention percentages under S3 and S4. Each retention is the sum of the smaller original and refitted fractional allocations for each candidate divided by the original subgroup places. Average over draws and then intervals (KHP) or imputations (SHARE). KHP counts are interval means, not unique persons. diff = (zh4 − zh3) − (ph4 − ph3), in percentage points. negative_draws reports direction in the indicated number of refits, not a p value. For SHARE this is a diagnostic based on averages across imputations by draw index. *_Fixed.csv is used for retention only. Ignore the eight placeholder columns a–h in those files. zl denotes zero payments without either need marker. Do not estimate retention with no original places.
median_diff, p25_diff and p75_diff describe the empirical distribution across refits and are not confidence limits.
""", encoding='utf8', newline='\n')

Path('B/requirements.txt').write_text(r"""numpy==2.3.5
pandas==2.2.3
matplotlib==3.10.8
scipy==1.17.0
scikit-learn==1.8.0

python-docx
PyMuPDF
""", encoding='utf8', newline='\n')

Path('B/prep.py').write_text(r"""import sys,pickle
from pathlib import Path
key=sys.argv[1]
s=(Path(__file__).parent/(key+'.py')).read_text().split('def fit(')[0].replace("a['hh age func","a.assign(female=(a.SEX if kr else a.gender).eq(2))['female hh age func")
exec(s)
key=sys.argv[1]
aux=[]
for j,tup in enumerate(D):
 a=data[j][2] if key in ('SHARE','KHP') else d
 age=a.agey if key.startswith('CN') else a.age
 sex=a.ragender.eq(2) if key.startswith('CN') else a.female
 print(j,len(age),sex.mean(),age.mean(),tup[2].sum(),(tup[2]*tup[3]).sum())
 aux.append(np.column_stack([(age-70)/10,sex]))
pickle.dump((N,D,aux),open(key+'.tmp','wb'))
""", encoding='utf8', newline='\n')

Path('B/analyse.py').write_text(r"""import numpy as np,pandas as pd,sys,pickle,os
from scipy.special import expit,logit
from pathlib import Path
from multiprocessing import Pool
study=sys.argv[1]
N,D,aux=pickle.load(open(study+'.tmp','rb'))
s=(Path(__file__).parent/(study+'.py')).read_text()
s=s[s.index('def fit('):s.index('   pack=')]
s=s.replace('   for j,h in groups:\n    x[j,1]', '   for j,h in groups:\n    x[j,1]')
exec(s+'''
   x=np.column_stack([x,aux[i]])
   pack=x,w,y,b,ff
   if study=='KHP':
    if i:train=[np.concatenate(z) for z in zip(*past)]
    past.append(pack)
    if not i:continue
   else:train=pack
   xx,ww,yy,bb,tt=train
   pred=np.zeros((8,n))
   orig=x.copy()
   for j,h in groups:orig[j,1]=rank(X[j,1],np.ones(len(j)))
   stable=np.zeros((2,n))
   for h in np.unique(ff):
    tr=(tt!=h)&(ww>0);te=ff==h
    for l in range(8):
     cols=list(range(4+2*(l%2)))+([6,7] if l>=4 else [])
     target=yy if l%4<2 else bb[:,0]
     beta=fit(xx[tr][:,cols],target[tr].astype(float),ww[tr])
     pred[l,te]=x[te][:,cols]@beta
     if l<2:stable[l,te]=orig[te][:,cols]@beta
   def choose(scores,wt):
    res=np.zeros_like(scores)
    for j,h in groups:
     for l in range(len(scores)):
      _,ix=np.unique(-scores[l,j],return_inverse=True);c=np.bincount(ix,weights=wt[j])
      res[l,j]=np.clip((np.ceil(wt[j].sum()*.2)-(c.cumsum()-c))/np.maximum(1,c),0,1)[ix]
     assert np.allclose(res[:,j]@wt[j],np.ceil(wt[j].sum()*.2))
    return res
   z=choose(pred,u);ev=np.array([y,y,b[:,0],b[:,0]]*2)*w
   cov=100*(z*ev).sum(1)/ev.sum(1)
   out.append((cov,choose(stable,np.ones(n)),i))
 return out
''')
bases={j:run((j,0)) for j in range(5 if study=='SHARE' else 1)}
def task(arg):
 j,seed=arg; rows=[]
 for (cov,q,i),(_,base,_) in zip(run(arg),bases[j]):
  X=D[i][0]; high=(X[:,2]>0)|(X[:,3]>0)
  row=[i,seed,*cov]
  for mask in [X[:,5]>0,(X[:,5]>0)&high,(X[:,5]==0)&high,(X[:,5]>0)&~high]:
   row.extend([mask.sum(),*base[:,mask].sum(1),*np.minimum(q,base)[:,mask].sum(1)])
  rows.append(row)
 return rows
nboot=int(os.getenv('B','200'))
cols=['part','seed']+list('abcdefgh')+[g+k for g in ['zero','zh','ph','zl'] for k in ['n','b3','b4','r3','r4']]
with Pool(int(os.getenv('WORKERS','2'))) as pool:
 rows=[]
 for rr in pool.imap(task,[(j,i) for i in range(nboot+1) for j in bases]):
  rows.extend(rr)
  if rr[0][1] in (0,5,20,50,100,nboot) and rr[0][0]==min(len(bases)-1,4) + int(study=='KHP'):pd.DataFrame(rows,columns=cols).to_csv(study+'_B.csv',index=False)
""", encoding='utf8', newline='\n')

Path('B/stable.py').write_text(r"""import numpy as np,pandas as pd,sys,pickle,os
from scipy.special import expit,logit
from pathlib import Path
from multiprocessing import Pool
study=sys.argv[1]
N,D,aux=pickle.load(open(study+'.tmp','rb'))
s=(Path(__file__).parent/(study+'.py')).read_text()
s=s[s.index('def fit('):s.index('   pack=')]
s=s.replace("rank(X[j,1],u[j])","rank(X[j,1],np.ones(len(j)))").replace("rng.integers(4173,size=4173)","rng.integers(N,size=N)")
exec(s+'''
   x=np.column_stack([x,aux[i]])
   pack=x,w,y,b,ff
   if study=='KHP':
    if i:train=[np.concatenate(z) for z in zip(*past)]
    past.append(pack)
    if not i:continue
   else:train=pack
   xx,ww,yy,bb,tt=train
   pred=np.zeros((2,n))
   orig=x.copy()
   for j,h in groups:orig[j,1]=rank(X[j,1],np.ones(len(j)))
   stable=np.zeros((2,n))
   for h in np.unique(ff):
    tr=(tt!=h)&(ww>0);te=ff==h
    for l in range(2):
     cols=list(range(4+2*(l%2)))+([6,7] if l>=4 else [])
     target=yy if l%4<2 else bb[:,0]
     beta=fit(xx[tr][:,cols],target[tr].astype(float),ww[tr])
     pred[l,te]=x[te][:,cols]@beta
     if l<2:stable[l,te]=orig[te][:,cols]@beta
   def choose(scores,wt):
    res=np.zeros_like(scores)
    for j,h in groups:
     for l in range(len(scores)):
      _,ix=np.unique(-scores[l,j],return_inverse=True);c=np.bincount(ix,weights=wt[j])
      res[l,j]=np.clip((np.ceil(wt[j].sum()*.2)-(c.cumsum()-c))/np.maximum(1,c),0,1)[ix]
     assert np.allclose(res[:,j]@wt[j],np.ceil(wt[j].sum()*.2))
    return res
   z=choose(pred,u)
   cov=np.zeros(8)
   out.append((cov,choose(stable,np.ones(n)),i))
 return out
''')
bases={j:run((j,0)) for j in range(5 if study=='SHARE' else 1)}
def task(arg):
 j,seed=arg; rows=[]
 for (cov,q,i),(_,base,_) in zip(run(arg),bases[j]):
  X=D[i][0]; high=(X[:,2]>0)|(X[:,3]>0)
  row=[i,seed,*cov]
  for mask in [X[:,5]>0,(X[:,5]>0)&high,(X[:,5]==0)&high,(X[:,5]>0)&~high]:
   row.extend([mask.sum(),*base[:,mask].sum(1),*np.minimum(q,base)[:,mask].sum(1)])
  rows.append(row)
 return rows
nboot=int(os.getenv('B','200'))
cols=['part','seed']+list('abcdefgh')+[g+k for g in ['zero','zh','ph','zl'] for k in ['n','b3','b4','r3','r4']]
with Pool(int(os.getenv('WORKERS','2'))) as pool:
 rows=[]
 for rr in pool.imap(task,[(j,i) for i in range(nboot+1) for j in bases]):
  rows.extend(rr)
  if rr[0][1] in (0,5,20,50,100,nboot) and rr[0][0]==min(len(bases)-1,4) + int(study=='KHP'):pd.DataFrame(rows,columns=cols).to_csv(study+'_Fixed.csv',index=False)
""", encoding='utf8', newline='\n')

Path('B/report.py').write_text(r"""import pandas as pd,numpy as np
from scipy.stats import t
from pathlib import Path
models=[];lists=[]
def report(k,x,y):
 assert sorted(x.seed.unique())==list(range(x.seed.max()+1)) and sorted(y.seed.unique())==list(range(int(k.startswith("MX")),y.seed.max()+1))
 x=x.copy()
 x['high0']=x.d-x.c;x['bar0']=x.b-x.a;x['gap0']=x.high0-x.bar0
 x['high1']=x.h-x.g;x['bar1']=x.f-x.e;x['gap1']=x.high1-x.bar1
 x['paired_change']=x.gap1-x.gap0
 row={"sample":k,"draws":x.seed.max()}
 for c in 'high0 bar0 gap0 high1 bar1 gap1 paired_change'.split():
  a=x.pivot(index='seed',columns='part',values=c).values
  if k=='KHP':a=a.mean(1,keepdims=True)
  assert np.isfinite(a).all()
  v=a[0].mean();m=a.shape[1];w=a[1:].var(0,ddof=1).mean();b=(1+1/m)*a[0].var(ddof=1) if m>1 else 0
  df=(m-1)*(1+w/b)**2 if b>0 else np.inf
  h=t.ppf(.975,df)*np.sqrt(w+b)
  row[c]=v;row[c+'_lo']=v-h;row[c+'_hi']=v+h
 models.append(row)
 z=y[y.seed>0].copy()
 for g in ['zero','zh','ph']:
  for l in ['3','4']:
   assert (z[g+'b'+l]>0).all()
   z[g+l]=100*z[g+'r'+l]/z[g+'b'+l]
 z['diff']=(z.zh4-z.zh3)-(z.ph4-z.ph3)
 q=z.groupby('seed').mean()
 rec={"sample":k,"draws":y.seed.max()}
 for col in ['zeron','zero3','zero4','zhn','zhb3','zhb4','zh3','zh4','phn','phb3','phb4','ph3','ph4','diff']:rec[col]=q[col].mean()
 rec['negative_draws']=int((q['diff']<0).sum())
 rec["median_diff"]=q["diff"].median();rec["p25_diff"]=q["diff"].quantile(.25);rec["p75_diff"]=q["diff"].quantile(.75)
 lists.append(rec)
for k in ['HRS','KHP','SHARE','CNperson','CNhh']:
 if not Path(k+'_B.csv').exists():continue
 x=pd.read_csv(k+'_B.csv');y=pd.read_csv(k+'_Fixed.csv')
 if x.seed.max()<200 or y.seed.max()<100:print('PENDING',k);continue
 report(k,x,y)
mx='MX_B1000.zip' if Path('MX_B1000.zip').exists() else 'MX_B_results.zip'
if Path(mx).exists():
 import zipfile
 with zipfile.ZipFile(mx) as z:
  a=pd.read_csv(z.open('mx_models.csv'));b=pd.read_csv(z.open('mx_retention.csv'))
 for yr in [2012,2015,2018]:
  u=a[a.start==yr].set_index(['extended','outcome','seed'])
  x=pd.concat([u.xs((f,o),level=(0,1))[cols] for f in [False,True] for o,cols in [('barrier',['S3','S4']),('burden',['S5','S6'])]],axis=1)
  x.columns=list('abcdefgh');x=x.reset_index();x['part']=yr
  v=b[b.part==yr];y=v[['draw','part']].drop_duplicates().set_index('draw')
  for (g,l),t0 in v.groupby(['group','rule']):
   t0=t0.set_index('draw');y[g+'n']=t0.n;y[g+'b'+str(l)]=t0.original;y[g+'r'+str(l)]=t0.shared
  report('MX'+str(yr),x,y.reset_index().rename(columns={'draw':'seed'}))
for name,rows in [('age_sex',models),('higher_need',lists)]:
 d=pd.DataFrame(rows);d.to_csv(name+'.csv',index=False)
 print(d[[c for c in d if c not in ['high0_lo','high0_hi','high1_lo','high1_hi','bar0_lo','bar0_hi','gap0_lo','gap0_hi','phn','phb3','phb4','zeron']]].round(2).to_string(index=False))
""", encoding='utf8', newline='\n')

Path('B/run.sh').write_text(r"""#!/bin/bash
set -eu
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
mkdir -p review
if [ "$#" -eq 0 ]; then set -- HRS KHP SHARE CNperson CNhh; fi
for k in "$@"; do
 python B/prep.py "$k"
 n=400; case "$k" in HRS|KHP) n=1000;; SHARE) n=200;; esac
 B=$n python B/analyse.py "$k"
 B=200 python B/stable.py "$k"
done
python B/report.py
""", encoding='utf8', newline='\n')

Path('MX_B.cmd').write_text(r"""@echo off
setlocal
cd /d "%~dp0"
set "OPENBLAS_NUM_THREADS=1"
set "OMP_NUM_THREADS=1"
if not exist ".mx_py312\Scripts\python.exe" (
 echo Place this file in the same folder as the extracted MHAS files with the existing .mx_py312 environment.
 pause
 exit /b 1
)
".mx_py312\Scripts\python.exe" -u -c "import sys,pathlib;exec(compile(pathlib.Path(sys.argv[1]).read_text(encoding='utf8').split('#PYTHON_START#')[-1], 'mx30.py','exec'))" "%~f0"
if errorlevel 1 echo Stopped. Do not use previous output.
pause
exit /b
#PYTHON_START#

from pathlib import Path
import numpy as np,pandas as pd,zipfile,hashlib,sys
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
import os
R=Path.cwd()
Y=[12,15,18,21,24]
files={}; checks=[];flow=[];rates=[];perf=[];over=[]
for p in R.rglob('*.[dD][tT][aA]'):
 files.setdefault(p.name.lower(),[]).append(p)
def read(name):
 paths=files.get(name.lower(),[])
 if len(paths)!=1:raise RuntimeError('Need exactly one extracted '+name+' found '+str(len(paths)))
 t=pd.read_stata(paths[0],convert_categoricals=False,preserve_dtypes=False)
 keys=['cunicah','np']
 for k in keys:
  names=[c for c in t if c.lower()==k]
  if not names:raise ValueError(name+' missing '+k)
  values=[]
  for col in names:
   a=t[col].astype(str).str.strip().str.replace(r'\.0+$','',regex=True)
   if not a.str.fullmatch('[0-9]+').all():raise ValueError(name+' invalid key '+col)
   values.append(a.astype('int64'))
  if any(not values[0].equals(v) for v in values[1:]):raise ValueError(name+' conflicting key '+k)
  t=t.drop(columns=names)
  t[k]=values[0]
 if t.duplicated(keys).any():raise ValueError(name+' duplicate person keys')
 t.columns=t.columns.str.lower()
 t=t.loc[:,~t.columns.isin(['unhhid','unhhidnp'])]
 if t.columns.has_duplicates:raise ValueError(name+' duplicate columns '+str(t.columns[t.columns.duplicated()].tolist()))
 print('Checked:',name,flush=True)
 return t.set_index(keys)
def num(x):return pd.to_numeric(x,errors='coerce')
def binary(a):return num(a).where(num(a).isin([1,2])).rsub(2)
def wave(y):
 suf='_'+str(y)
 def sub(t):return t.filter(regex=suf+'$').rename(columns=lambda c:c[:-3]).apply(num)
 name={12:'sect_a_c_d_e_pc_f_h_i_em',18:'sect_a_c_d_f_e_pc_h_i'}.get(y,'sect_a_c_d_e_pc_f_h_i')
 c=sub(read(f'{name}_20{y}.dta'));d=sub(read(f'sect_d_imputed_20{y}.dta'))
 m=sub(master)[['age','sex','tipent','factori','subhog']]
 a=m.join(c[['c1','d15','d16c','d12c','h13','h16a','h17a','h18a','h19a']])
 a['inc']=np.nan
 if y!=24:
  i=sub(read(f'income_20{y}.dta'))
  a['inc']=i.income
  a['unit']=a.inc.groupby([a.index.get_level_values(0),a.subhog]).transform('sum',min_count=1)
  a.loc[~a.tipent.isin([1,2,3,4])|a.inc.isna(),'unit']=np.nan
 else:a['unit']=np.nan
 items=['d6']+['d9_'+str(i+int(y<18)) for i in [1,2,3]]+['d12a']
 v=d[['imam'+k for k in items]].copy()
 v=v.where(v.ge(0)&~v.isin([777777,888888,999999]))
 a['oop']=v.mul([1,1,1,1,12],axis=1).sum(axis=1,min_count=5)
 flags=d[[(k+'_imp' if y<21 else 'dum'+k) for k in items]]
 a['clean']=flags.eq(0).all(axis=1).reindex(a.index,fill_value=False)
 a['bar']=binary(a.d16c).where(a.d15.eq(1)).mask(a.d15.eq(2)&~a.d16c.eq(1),0)
 a['med']=binary(a.d12c)
 a['adl']=a[['h13','h16a','h17a','h18a','h19a']].apply(lambda x:x.map({1:1,2:0,6:1})).sum(axis=1,min_count=5)
 a['poor']=a.c1.ge(4).astype(float).where(a.c1.between(1,5))
 a['direct']=a.tipent.isin([1,2])
 a.loc[~a.direct,['bar','med']]=np.nan
 checks.append(dict(year=2000+y,core=len(c),core_outside_master=len(c.index.difference(m.index)),core_no_cost_key=len(c.index.difference(d.index)),direct=a.direct.sum(),age_invalid=(a.direct&~a.age.between(0,120)).sum(),cost_known=a.loc[a.direct,'oop'].count(),zero=(a.direct&a.oop.eq(0)).sum(),income_known=a.loc[a.direct,'inc'].count(),income_nonpositive=(a.direct&a.inc.le(0)).sum(),flag_codes=','.join(map(str,np.unique(flags.to_numpy().ravel())))))
 return a
def score(x,y,w,z):
 if y.nunique()<2:return np.full(len(z),np.nan)
 sc=StandardScaler().fit(x)
 model=LogisticRegression(C=1,max_iter=1000).fit(sc.transform(x),y,sample_weight=w/w.mean())
 return model.predict_proba(sc.transform(z))[:,1]
def select(s,k):
 t=np.sort(s)[-k];return (s>t)*1.+(s==t)*((k-(s>t).sum())/(s==t).sum())
policy=[];gap=[];ci=[]
def evaluate(a,b,y,den,mode):
 ok=a.direct&a.age.between(60,120)&a.bar.eq(0)&a[den].gt(0)&a.factori.gt(0)&a.oop.notna()&a.adl.notna()&a.poor.notna()
 if mode.startswith('common'):
  ok &= a.inc.gt(0)&a.unit.gt(0)
 if mode=='noimp':ok &= a.clean
 x=a.loc[ok].copy();f=b.loc[ok]
 x['ratio']=x.oop/(12*x[den]);x['zero']=x.oop.eq(0).astype(int);x['log']=np.log1p(x.ratio)
 x['rank']=x[den].rank(pct=True);x['bar']=f.bar;x['med']=f.med
 x['bur']=(f.oop/(12*f[den])).where(f[den].gt(0))
 x['fold']=[int(hashlib.sha256(str(i).encode()).hexdigest(),16)%5 for i in x.index.get_level_values(0)]
 obs=x.bar.notna()
 if y!=21:obs &= x.bur.notna()
 if mode.startswith('common') and y!=21:obs &= f.inc.gt(0)&f.unit.gt(0)
 if mode=='noimp':obs &= f.clean
 if mode=='restricted':obs0=x.ratio.le(.1);x=x[obs0];obs=obs[obs0];f=f[obs0]
 x["rank"]=x[den].rank(pct=True)
 tag=dict(window=f'20{y}-20{y+3}',denominator=den,analysis=mode)
 flow.append(dict(**tag,baseline=len(x),next_of_kin=f.tipent.eq(5).sum(),proxy=f.tipent.isin([3,4]).sum(),bar_known=x.bar.count(),paired=obs.sum(),zero=x.zero.sum()))
 if obs.sum()<30:return None
 cols=['age','rank','poor','adl','log','zero']
 risk=~f.tipent.eq(5) if mode=='exclude_NOK' else pd.Series(True,index=x.index)
 assert not (obs&~risk).any()
 p=score(x.loc[risk,cols],obs[risk].astype(int),x.factori[risk],x[cols])
 x['w']=x.factori/np.maximum(p,.01);x['observed']=obs;x.w=x.w.clip(upper=x.loc[obs,'w'].quantile(.99)).where(obs,0)
 for g,u in x[obs].groupby('zero'):
  for out in ['bar','med','bur']:
   t=u.dropna(subset=[out]);ev=t[out].gt(.1 if out=='bur' else 0)
   if len(t):rates.append(dict(**tag,zero=g,outcome=out,n=len(t),events=ev.sum(),weighted_rate=np.average(ev,weights=t.w)))
 return x

def stability(waves,B):
 tests=[evaluate(waves[y],waves[y+3],y,'inc','original') for y in [12,15,18]]
 x=tests[0];g=pd.factorize(x.index.get_level_values(0))[0];n=g.max()+1
 base=['rank','adl','poor'];cols=['age','rank','poor','adl','log','zero']
 caps=[.1,.2,.3,.19,.21];rows=[];rng=np.random.default_rng(3400)
 def fitlist(rep):
  tr=x.iloc[rep].copy()
  if len(rep) and not np.array_equal(rep,np.arange(len(x))):
   p=score(tr[cols],tr.observed.astype(int),tr.factori,tr[cols])
   w=tr.factori.to_numpy()/np.maximum(p,.01)
   tr['w']=np.minimum(w,np.quantile(w[tr.observed],.99))
  tr=tr[tr.observed]
  ans=[np.zeros((2,len(t))) for t in tests]
  for h in range(5):
   a=tr[tr.fold!=h]
   for k,c in enumerate([base,base+['log','zero']]):
    z=pd.concat([t.loc[t.fold==h,c] for t in tests])
    v=score(a[c],a.bar.gt(0).astype(int),a.w,z);assert np.isfinite(v).all()
    start=0
    for i,t in enumerate(tests):
     m=t.fold.eq(h).to_numpy();ans[i][k,m]=v[start:start+m.sum()];start+=m.sum()
  return [np.array([[select(s,int(np.ceil(c*len(s)))) for c in caps] for s in pred]) for pred in ans]
 a=fitlist(np.arange(len(x)));sums=[np.zeros_like(v) for v in a];ols=[];bins=[]
 for i,t in enumerate(tests):
  for label,mask in [('zh',(t.zero>0)&((t.adl>0)|(t.poor>0))),('ph',(t.zero==0)&((t.adl>0)|(t.poor>0))),('zero',t.zero>0)]:
   for flag in [0,1]:
    ix=np.flatnonzero(mask.to_numpy()==flag)
    bins.append((i,label,flag,ix))
 for j in range(B):
  count=np.bincount(rng.integers(n,size=n),minlength=n)
  b=fitlist(np.repeat(np.arange(len(x)),count[g]))
  for i,label,flag,ix in bins:
   r=a[i][:,:3,ix];z=b[i][:,:3,ix];h=np.minimum(r,z).sum(2)
   draws.extend([['MX',2012+3*i,j+1,label,flag,k+3,c,len(ix),r[k,m].sum(),z[k,m].sum(),h[k,m]] for k in range(2) for m,c in enumerate(caps[:3])])
  ols.append([np.minimum(o,v).sum(2)/o.sum(2) for o,v in zip(a,b)])
  for i,v in enumerate(b):
   assert np.allclose(v.sum(2),a[i].sum(2));sums[i]+=v
  if j%10==9:print(j+1,'of',B,flush=True)
 for i,t in enumerate(tests):
  w=t.w.to_numpy()*t.bar.eq(1).to_numpy();edge=100*(a[i][1]-a[i][0])@w/w.sum()
  for k in range(2):
   for m,c in enumerate(caps[:3]):
    o=np.array(ols)[:,i,k,m];q=sums[i][k,m]/B;r=a[i][k,m]
    rows.append(['MX',2012+i*3,k+3,c,len(q),r.sum(),o.mean(),*np.percentile(o,[5,95]),r@(q>=.8)/r.sum(),((q>.2)&(q<.8)).mean(),np.minimum(a[i][0,m],a[i][1,m]).sum()/r.sum(),edge[3],edge[1],edge[4]])
 return pd.DataFrame(rows,columns='study part rule capacity n slots overlap p05 p95 stable uncertain across gain19 gain20 gain21'.split())

def run34(waves,B):
 tests=[evaluate(waves[y],waves[y+3],y,'inc','original') for y in [12,15,18]]
 ids=[t.index.get_level_values(0) for t in tests]
 keys=pd.Index(np.unique(np.concatenate(ids)))
 codes=[keys.get_indexer(i) for i in ids]
 rng=np.random.default_rng(4501)
 rows=[]
 for b in range(B+1):
  m=np.bincount(rng.integers(len(keys),size=len(keys)),minlength=len(keys)) if b else np.ones(len(keys),int)
  samples=[]
  for t,g in zip(tests,codes):
   a=t.iloc[np.repeat(np.arange(len(t)),m[g])].reset_index(drop=True).copy()
   a['rank']=a.inc.rank(pct=True)
   cols=['age','rank','poor','adl','log','zero']
   v=a.factori.to_numpy()/np.maximum(score(a[cols],a.observed.astype(int),a.factori,a[cols]),.01)
   a['w']=np.minimum(v,np.quantile(v[a.observed],.99))*a.observed
   samples.append(a)
  tr=samples[0].loc[lambda x:x.observed]
  ans=[np.zeros((4,len(t))) for t in samples]
  base=['rank','adl','poor']+(['age','sex'] if extended else [])
  for h in range(5):
   a=tr[tr.fold!=h]
   for k,c in enumerate([base,base+['log','zero']]*2):
    z=pd.concat([t.loc[t.fold==h,c] for t in samples])
    v=score(a[c],(a.bar.gt(0) if k<2 else a.bur.gt(.1)).astype(int),a.w,z)
    assert np.isfinite(v).all()
    start=0
    for i,t in enumerate(samples):
     mask=t.fold.eq(h).to_numpy()
     ans[i][k,mask]=v[start:start+mask.sum()]
     start+=mask.sum()
  for i,t in enumerate(samples):
   for cap in [20]:
    z=np.array([select(q,int(np.ceil(len(t)*(cap/100)))) for q in [*ans[i],t.ratio.to_numpy()]])
    assert np.allclose(z.sum(1),np.ceil(len(t)*(cap/100)))
    for end,e in [('burden',t.bur.gt(.1)),('barrier',t.bar.gt(0)),('barrier_only',t.bar.gt(0)&t.bur.le(.1))]:
     w=(t.w*e).to_numpy()
     
     rows.append([2012+3*i,b,cap,end,*(100*(z@w)/w.sum())])
  if b%50==0:print(b,'of',B,flush=True)
 return pd.DataFrame(rows,columns='start seed capacity outcome S3 S4 S5 S6 S2'.split())

draws=[]
master=read('master_follow_up_file_2024.dta')
waves={y:wave(y) for y in [12,15,18,21]}
for j,y in enumerate([12,15,18]):
 t=evaluate(waves[y],waves[y+3],y,'inc','original')
 assert len(t)==[4095,5423,4723][j] and t.observed.sum()==[3059,3591,3266][j]
 assert t.sex.notna().all() and t.sex.nunique()==2 and [2379,3285,2884][j] in t.sex.value_counts().values
out=stability(waves,100)
x=pd.DataFrame(draws,columns='study part draw group flag rule capacity n original refit shared'.split())
x=x[(x.capacity==.2)&(x.flag==1)]
frames=[]
for extended in [False,True]:
 q=run34(waves,200)
 q=q[q.outcome!='barrier_only'].copy()
 q['extended']=extended
 assert np.isfinite(q[['S3','S4','S5','S6']]).all().all()
 if not extended:
  r=q[q.seed==0].set_index('outcome')
  np.testing.assert_allclose((r.S6-r.S5).loc['burden'].values,[8.72,10.35,4.87],atol=.012)
  np.testing.assert_allclose((r.S4-r.S3).loc['barrier'].values,[1.23,13.64,2.71],atol=.012)
 frames.append(q)
with zipfile.ZipFile('MX_B_results.tmp','w',8) as z:
 z.writestr('mx_retention.csv',x.to_csv(index=False))
 z.writestr('mx_models.csv',pd.concat(frames).to_csv(index=False))
Path('MX_B_results.tmp').replace('MX_B_results.zip')
print('Done. Return MX_B_results.zip only.')
""", encoding='utf8', newline='\r\n')

Path('MX_B1000.cmd').write_text(r"""@echo off
setlocal
cd /d "%~dp0"
set "OPENBLAS_NUM_THREADS=1"
set "OMP_NUM_THREADS=1"
if not exist ".mx_py312\Scripts\python.exe" (
 echo Place this file in the same folder as the extracted MHAS files with the existing .mx_py312 environment.
 pause
 exit /b 1
)
".mx_py312\Scripts\python.exe" -u -c "import sys,pathlib;exec(compile(pathlib.Path(sys.argv[1]).read_text(encoding='utf8').split('#PYTHON_START#')[-1], 'mx30.py','exec'))" "%~f0"
if errorlevel 1 echo Stopped. Do not use previous output.
pause
exit /b
#PYTHON_START#

from pathlib import Path
import numpy as np,pandas as pd,zipfile,hashlib,sys
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
import os
R=Path.cwd()
Y=[12,15,18,21,24]
files={}; checks=[];flow=[];rates=[];perf=[];over=[]
for p in R.rglob('*.[dD][tT][aA]'):
 files.setdefault(p.name.lower(),[]).append(p)
def read(name):
 paths=files.get(name.lower(),[])
 if len(paths)!=1:raise RuntimeError('Need exactly one extracted '+name+' found '+str(len(paths)))
 t=pd.read_stata(paths[0],convert_categoricals=False,preserve_dtypes=False)
 keys=['cunicah','np']
 for k in keys:
  names=[c for c in t if c.lower()==k]
  if not names:raise ValueError(name+' missing '+k)
  values=[]
  for col in names:
   a=t[col].astype(str).str.strip().str.replace(r'\.0+$','',regex=True)
   if not a.str.fullmatch('[0-9]+').all():raise ValueError(name+' invalid key '+col)
   values.append(a.astype('int64'))
  if any(not values[0].equals(v) for v in values[1:]):raise ValueError(name+' conflicting key '+k)
  t=t.drop(columns=names)
  t[k]=values[0]
 if t.duplicated(keys).any():raise ValueError(name+' duplicate person keys')
 t.columns=t.columns.str.lower()
 t=t.loc[:,~t.columns.isin(['unhhid','unhhidnp'])]
 if t.columns.has_duplicates:raise ValueError(name+' duplicate columns '+str(t.columns[t.columns.duplicated()].tolist()))
 print('Checked:',name,flush=True)
 return t.set_index(keys)
def num(x):return pd.to_numeric(x,errors='coerce')
def binary(a):return num(a).where(num(a).isin([1,2])).rsub(2)
def wave(y):
 suf='_'+str(y)
 def sub(t):return t.filter(regex=suf+'$').rename(columns=lambda c:c[:-3]).apply(num)
 name={12:'sect_a_c_d_e_pc_f_h_i_em',18:'sect_a_c_d_f_e_pc_h_i'}.get(y,'sect_a_c_d_e_pc_f_h_i')
 c=sub(read(f'{name}_20{y}.dta'));d=sub(read(f'sect_d_imputed_20{y}.dta'))
 m=sub(master)[['age','sex','tipent','factori','subhog']]
 a=m.join(c[['c1','d15','d16c','d12c','h13','h16a','h17a','h18a','h19a']])
 a['inc']=np.nan
 if y!=24:
  i=sub(read(f'income_20{y}.dta'))
  a['inc']=i.income
  a['unit']=a.inc.groupby([a.index.get_level_values(0),a.subhog]).transform('sum',min_count=1)
  a.loc[~a.tipent.isin([1,2,3,4])|a.inc.isna(),'unit']=np.nan
 else:a['unit']=np.nan
 items=['d6']+['d9_'+str(i+int(y<18)) for i in [1,2,3]]+['d12a']
 v=d[['imam'+k for k in items]].copy()
 v=v.where(v.ge(0)&~v.isin([777777,888888,999999]))
 a['oop']=v.mul([1,1,1,1,12],axis=1).sum(axis=1,min_count=5)
 flags=d[[(k+'_imp' if y<21 else 'dum'+k) for k in items]]
 a['clean']=flags.eq(0).all(axis=1).reindex(a.index,fill_value=False)
 a['bar']=binary(a.d16c).where(a.d15.eq(1)).mask(a.d15.eq(2)&~a.d16c.eq(1),0)
 a['med']=binary(a.d12c)
 a['adl']=a[['h13','h16a','h17a','h18a','h19a']].apply(lambda x:x.map({1:1,2:0,6:1})).sum(axis=1,min_count=5)
 a['poor']=a.c1.ge(4).astype(float).where(a.c1.between(1,5))
 a['direct']=a.tipent.isin([1,2])
 a.loc[~a.direct,['bar','med']]=np.nan
 checks.append(dict(year=2000+y,core=len(c),core_outside_master=len(c.index.difference(m.index)),core_no_cost_key=len(c.index.difference(d.index)),direct=a.direct.sum(),age_invalid=(a.direct&~a.age.between(0,120)).sum(),cost_known=a.loc[a.direct,'oop'].count(),zero=(a.direct&a.oop.eq(0)).sum(),income_known=a.loc[a.direct,'inc'].count(),income_nonpositive=(a.direct&a.inc.le(0)).sum(),flag_codes=','.join(map(str,np.unique(flags.to_numpy().ravel())))))
 return a
def score(x,y,w,z):
 if y.nunique()<2:return np.full(len(z),np.nan)
 sc=StandardScaler().fit(x)
 model=LogisticRegression(C=1,max_iter=1000).fit(sc.transform(x),y,sample_weight=w/w.mean())
 return model.predict_proba(sc.transform(z))[:,1]
def select(s,k):
 t=np.sort(s)[-k];return (s>t)*1.+(s==t)*((k-(s>t).sum())/(s==t).sum())
policy=[];gap=[];ci=[]
def evaluate(a,b,y,den,mode):
 ok=a.direct&a.age.between(60,120)&a.bar.eq(0)&a[den].gt(0)&a.factori.gt(0)&a.oop.notna()&a.adl.notna()&a.poor.notna()
 if mode.startswith('common'):
  ok &= a.inc.gt(0)&a.unit.gt(0)
 if mode=='noimp':ok &= a.clean
 x=a.loc[ok].copy();f=b.loc[ok]
 x['ratio']=x.oop/(12*x[den]);x['zero']=x.oop.eq(0).astype(int);x['log']=np.log1p(x.ratio)
 x['rank']=x[den].rank(pct=True);x['bar']=f.bar;x['med']=f.med
 x['bur']=(f.oop/(12*f[den])).where(f[den].gt(0))
 x['fold']=[int(hashlib.sha256(str(i).encode()).hexdigest(),16)%5 for i in x.index.get_level_values(0)]
 obs=x.bar.notna()
 if y!=21:obs &= x.bur.notna()
 if mode.startswith('common') and y!=21:obs &= f.inc.gt(0)&f.unit.gt(0)
 if mode=='noimp':obs &= f.clean
 if mode=='restricted':obs0=x.ratio.le(.1);x=x[obs0];obs=obs[obs0];f=f[obs0]
 x["rank"]=x[den].rank(pct=True)
 tag=dict(window=f'20{y}-20{y+3}',denominator=den,analysis=mode)
 flow.append(dict(**tag,baseline=len(x),next_of_kin=f.tipent.eq(5).sum(),proxy=f.tipent.isin([3,4]).sum(),bar_known=x.bar.count(),paired=obs.sum(),zero=x.zero.sum()))
 if obs.sum()<30:return None
 cols=['age','rank','poor','adl','log','zero']
 risk=~f.tipent.eq(5) if mode=='exclude_NOK' else pd.Series(True,index=x.index)
 assert not (obs&~risk).any()
 p=score(x.loc[risk,cols],obs[risk].astype(int),x.factori[risk],x[cols])
 x['w']=x.factori/np.maximum(p,.01);x['observed']=obs;x.w=x.w.clip(upper=x.loc[obs,'w'].quantile(.99)).where(obs,0)
 for g,u in x[obs].groupby('zero'):
  for out in ['bar','med','bur']:
   t=u.dropna(subset=[out]);ev=t[out].gt(.1 if out=='bur' else 0)
   if len(t):rates.append(dict(**tag,zero=g,outcome=out,n=len(t),events=ev.sum(),weighted_rate=np.average(ev,weights=t.w)))
 return x

def stability(waves,B):
 tests=[evaluate(waves[y],waves[y+3],y,'inc','original') for y in [12,15,18]]
 x=tests[0];g=pd.factorize(x.index.get_level_values(0))[0];n=g.max()+1
 base=['rank','adl','poor'];cols=['age','rank','poor','adl','log','zero']
 caps=[.1,.2,.3,.19,.21];rows=[];rng=np.random.default_rng(3400)
 def fitlist(rep):
  tr=x.iloc[rep].copy()
  if len(rep) and not np.array_equal(rep,np.arange(len(x))):
   p=score(tr[cols],tr.observed.astype(int),tr.factori,tr[cols])
   w=tr.factori.to_numpy()/np.maximum(p,.01)
   tr['w']=np.minimum(w,np.quantile(w[tr.observed],.99))
  tr=tr[tr.observed]
  ans=[np.zeros((2,len(t))) for t in tests]
  for h in range(5):
   a=tr[tr.fold!=h]
   for k,c in enumerate([base,base+['log','zero']]):
    z=pd.concat([t.loc[t.fold==h,c] for t in tests])
    v=score(a[c],a.bar.gt(0).astype(int),a.w,z);assert np.isfinite(v).all()
    start=0
    for i,t in enumerate(tests):
     m=t.fold.eq(h).to_numpy();ans[i][k,m]=v[start:start+m.sum()];start+=m.sum()
  return [np.array([[select(s,int(np.ceil(c*len(s)))) for c in caps] for s in pred]) for pred in ans]
 a=fitlist(np.arange(len(x)));sums=[np.zeros_like(v) for v in a];ols=[];bins=[]
 for i,t in enumerate(tests):
  for label,mask in [('zh',(t.zero>0)&((t.adl>0)|(t.poor>0))),('ph',(t.zero==0)&((t.adl>0)|(t.poor>0))),('zero',t.zero>0)]:
   for flag in [0,1]:
    ix=np.flatnonzero(mask.to_numpy()==flag)
    bins.append((i,label,flag,ix))
 for j in range(B):
  count=np.bincount(rng.integers(n,size=n),minlength=n)
  if j<100:continue
  b=fitlist(np.repeat(np.arange(len(x)),count[g]))
  for i,label,flag,ix in bins:
   r=a[i][:,:3,ix];z=b[i][:,:3,ix];h=np.minimum(r,z).sum(2)
   draws.extend([['MX',2012+3*i,j+1,label,flag,k+3,c,len(ix),r[k,m].sum(),z[k,m].sum(),h[k,m]] for k in range(2) for m,c in enumerate(caps[:3])])
  ols.append([np.minimum(o,v).sum(2)/o.sum(2) for o,v in zip(a,b)])
  for i,v in enumerate(b):
   assert np.allclose(v.sum(2),a[i].sum(2));sums[i]+=v
  if j%10==9:print(j+1,'of',B,flush=True)
 for i,t in enumerate(tests):
  w=t.w.to_numpy()*t.bar.eq(1).to_numpy();edge=100*(a[i][1]-a[i][0])@w/w.sum()
  for k in range(2):
   for m,c in enumerate(caps[:3]):
    o=np.array(ols)[:,i,k,m];q=sums[i][k,m]/B;r=a[i][k,m]
    rows.append(['MX',2012+i*3,k+3,c,len(q),r.sum(),o.mean(),*np.percentile(o,[5,95]),r@(q>=.8)/r.sum(),((q>.2)&(q<.8)).mean(),np.minimum(a[i][0,m],a[i][1,m]).sum()/r.sum(),edge[3],edge[1],edge[4]])
 return pd.DataFrame(rows,columns='study part rule capacity n slots overlap p05 p95 stable uncertain across gain19 gain20 gain21'.split())

def run34(waves,B):
 tests=[evaluate(waves[y],waves[y+3],y,'inc','original') for y in [12,15,18]]
 ids=[t.index.get_level_values(0) for t in tests]
 keys=pd.Index(np.unique(np.concatenate(ids)))
 codes=[keys.get_indexer(i) for i in ids]
 rng=np.random.default_rng(4501)
 rows=[]
 for b in range(B+1):
  m=np.bincount(rng.integers(len(keys),size=len(keys)),minlength=len(keys)) if b else np.ones(len(keys),int)
  if 0<b<=200:continue
  samples=[]
  for t,g in zip(tests,codes):
   a=t.iloc[np.repeat(np.arange(len(t)),m[g])].reset_index(drop=True).copy()
   a['rank']=a.inc.rank(pct=True)
   cols=['age','rank','poor','adl','log','zero']
   v=a.factori.to_numpy()/np.maximum(score(a[cols],a.observed.astype(int),a.factori,a[cols]),.01)
   a['w']=np.minimum(v,np.quantile(v[a.observed],.99))*a.observed
   samples.append(a)
  tr=samples[0].loc[lambda x:x.observed]
  ans=[np.zeros((4,len(t))) for t in samples]
  base=['rank','adl','poor']+(['age','sex'] if extended else [])
  for h in range(5):
   a=tr[tr.fold!=h]
   for k,c in enumerate([base,base+['log','zero']]*2):
    z=pd.concat([t.loc[t.fold==h,c] for t in samples])
    v=score(a[c],(a.bar.gt(0) if k<2 else a.bur.gt(.1)).astype(int),a.w,z)
    assert np.isfinite(v).all()
    start=0
    for i,t in enumerate(samples):
     mask=t.fold.eq(h).to_numpy()
     ans[i][k,mask]=v[start:start+mask.sum()]
     start+=mask.sum()
  for i,t in enumerate(samples):
   for cap in [20]:
    z=np.array([select(q,int(np.ceil(len(t)*(cap/100)))) for q in [*ans[i],t.ratio.to_numpy()]])
    assert np.allclose(z.sum(1),np.ceil(len(t)*(cap/100)))
    for end,e in [('burden',t.bur.gt(.1)),('barrier',t.bar.gt(0)),('barrier_only',t.bar.gt(0)&t.bur.le(.1))]:
     w=(t.w*e).to_numpy()
     
     rows.append([2012+3*i,b,cap,end,*(100*(z@w)/w.sum())])
  if b%50==0:print(b,'of',B,flush=True)
 return pd.DataFrame(rows,columns='start seed capacity outcome S3 S4 S5 S6 S2'.split())

draws=[]
master=read('master_follow_up_file_2024.dta')
waves={y:wave(y) for y in [12,15,18,21]}
for j,y in enumerate([12,15,18]):
 t=evaluate(waves[y],waves[y+3],y,'inc','original')
 assert len(t)==[4095,5423,4723][j] and t.observed.sum()==[3059,3591,3266][j]
 assert t.sex.notna().all() and t.sex.nunique()==2 and [2379,3285,2884][j] in t.sex.value_counts().values
with zipfile.ZipFile('MX_B_results.zip') as src:
 prev=pd.read_csv(src.open('mx_models.csv'))
 ret=pd.read_csv(src.open('mx_retention.csv'))
assert len(prev)==2412 and len(ret)==1800
out=stability(waves,200)
x=pd.DataFrame(draws,columns='study part draw group flag rule capacity n original refit shared'.split())
x=x[(x.capacity==.2)&(x.flag==1)]
frames=[]
for extended in [False,True]:
 q=run34(waves,1000)
 q=q[q.outcome!='barrier_only'].copy()
 q['extended']=extended
 assert np.isfinite(q[['S3','S4','S5','S6']]).all().all()
 if not extended:
  r=q[q.seed==0].set_index('outcome')
  np.testing.assert_allclose((r.S6-r.S5).loc['burden'].values,[8.72,10.35,4.87],atol=.012)
  np.testing.assert_allclose((r.S4-r.S3).loc['barrier'].values,[1.23,13.64,2.71],atol=.012)
 orig=prev[prev.extended==extended]
 def check(a):return a[a.seed==0].sort_values(['start','outcome'])[['S3','S4','S5','S6','S2']].values
 np.testing.assert_allclose(check(q),check(orig),atol=1e-6)
 frames.extend([orig,q[q.seed>200]])
x=pd.concat([ret,x])
assert len(x)==3600 and len(pd.concat(frames))==12012
with zipfile.ZipFile('MX_B1000.tmp','w',8) as z:
 z.writestr('mx_retention.csv',x.to_csv(index=False))
 z.writestr('mx_models.csv',pd.concat(frames).to_csv(index=False))
Path('MX_B1000.tmp').replace('MX_B1000.zip')
print('Done. Return MX_B1000.zip only.')
""", encoding='utf8', newline='\r\n')
