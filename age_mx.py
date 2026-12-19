"""Linux entry point for MHAS Table S24 and the 200-refit precursor to Table S36 after generating B/ and MX_B1000.cmd."""
from pathlib import Path
import sys
# Use the original analysis definitions with all seeds in one pass.
s=Path('MX_B1000.cmd').read_text().split('#PYTHON_START#')[-1]
s=s.replace("R=Path.cwd()", "R=Path('raw73')")
s=s.replace('  if j<100:continue','').replace('  if 0<b<=200:continue','')
s=s[:s.index("with zipfile.ZipFile('MX_B_results.zip')")] + s[s.index('out=stability(waves,200)'):]
s=s[:s.index('frames=[]')] + """
extended=True
q=run34(waves,1000)
q=q[q.outcome!='barrier_only'].copy()
q['extended']=True
q.to_csv('mx_extended.csv',index=False)
x.to_csv('mx_stable.csv',index=False)
"""
if __name__=='__main__':
 if sys.argv[1]=='fit':
  exec(compile(s,'mh_age','exec'))
 elif sys.argv[1]=='combine':
  import zipfile,pandas as pd
  a=pd.read_csv('MX_coverage.csv')
  a=a[(a.capacity==20)&(a.outcome!='barrier_only')].copy()
  a['extended']=False
  q=pd.concat([a,pd.read_csv('mx_extended.csv')])
  x=pd.read_csv('mx_stable.csv')
  assert len(x)==3600 and len(q)==12012
  with zipfile.ZipFile('MX_B1000.zip','w',8) as z:
   z.writestr('mx_retention.csv',x.to_csv(index=False))
   z.writestr('mx_models.csv',q.to_csv(index=False))
 else:raise ValueError('Expected fit or combine')
