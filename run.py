import os,sys,subprocess
from pathlib import Path
here=Path(__file__).resolve().parent
mode=sys.argv[1] if len(sys.argv)>1 else 'demo'
if mode not in ['demo','smoke','full']:raise SystemExit('Expected demo, smoke or full')
def run(task,b=0):
 subprocess.run([sys.executable,str(here/(task+'.py'))],check=True,env=dict(os.environ,B=str(b),OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1'))
if mode=='demo':run('demo')
else:
 if Path.cwd().is_relative_to(here):raise SystemExit('Run from a private directory outside the repository')
 for k,b in [('HRS',2000),('KHP',2000),('SHARE',200),('CNhh',400),('CNperson',400),('MX',1000)]:run(k,b if mode=='full' else 2)
 run('assemble')
 if mode=='full':
  for k in ['intervals','switch','figures']:run(k)
