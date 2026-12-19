"""One fresh private directory, core and supplementary analyses. Python 3.12, Linux."""
import sys,os,subprocess
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
code=Path(__file__).resolve().parent
studies=['SHARE','MX','HRS','KHP','CNperson','CNhh']
def task(name,*args,workers=2):
    cmd=['bash','B/run.sh',*args] if name=='B' else [sys.executable,str((Path.cwd() if name=='B/report' else code)/(name+'.py')),*args]
    if name=='section_h':
        cmd=['bash',str(code/'section_h'/'run.sh'),'prepared']
    label='_'.join([name,*args]).replace('/','_')
    print('Starting',label,flush=True)
    env=dict(os.environ,OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',WORKERS=str(workers),REFIT_JOBS='3',STUDY_JOBS='2')
    with open(Path('logs')/(label+'.log'),'w') as out:
        subprocess.run(cmd,check=True,stdout=out,stderr=subprocess.STDOUT,env=env)
    print('Completed',label,flush=True)

def sequence(tasks):
    for args in tasks:task(*args)

def main():
    if Path.cwd().is_relative_to(code):raise SystemExit('Work outside the repository')
    unexpected=[f.name for f in Path.cwd().iterdir() if f.name not in ('review','raw73') and f.suffix.lower()!='.zip']
    if unexpected or Path('MX_B1000.zip').exists():raise SystemExit('Start with licensed inputs only')
    Path('logs').mkdir()
    # Extract RAND once before concurrent readers start.
    from zipfile import ZipFile
    target=Path('review/randhrs1992_2022v2.dta')
    with ZipFile('randhrs1992_2022v2_STATA.zip') as z:
        if not target.exists():z.extract(target.name,target.parent)
        with target.open('rb') as a,z.open(target.name) as b:
            while True:
                chunk=b.read(4194304)
                if a.read(4194304)!=chunk:raise ValueError('RAND extract differs from release')
                if not chunk:break
    task('reproduce_S24_S36')
    with ThreadPoolExecutor(7) as pool:
        core=pool.submit(task,'run','full',workers=3)
        age=pool.submit(task,'B','SHARE','KHP','HRS','CNperson','CNhh',workers=3)
        mexico=pool.submit(task,'age_mx','fit')
        prep=pool.submit(task,'prepare_outreach',*studies)
        lines=pool.submit(sequence,[('joint40','EU'),('joint40','CN'),('pool40',),('kr_line',)])
        other=pool.submit(sequence,[('us_line',),('HRS_yield_refit',),('audit24',),('denom25',),('scales','CN'),('scales','SHARE')])
        mx=pool.submit(sequence,[(x,) for x in ['mx_eligibility','eligibility','mx_flow','mx23','mx30','mx32']])
        prep.result()
        final_h=pool.submit(task,'section_h')
        groups=pool.submit(sequence,[('joint',),('near_capacity',),('function_refits',),('function_summary',)])
        threshold=pool.submit(task,'thresholds')
        checks=[pool.submit(task,t,k) for k in studies for t in ('detail','diagnostics')]
        core.result()
        threshold.result()
        task('thresholds','combine')
        task('legacy_intervals')
        age.result()
        mexico.result()
        task('age_mx','combine')
        task('B/report')
        task('observation_refits')
        for f in [lines,other,mx,groups,final_h,*checks]:f.result()
    task('section_h/figure2')
    task('run','verify')
    task('verify_extended')
    task('verify_supplement')
    task('supplement_tables')
if __name__=='__main__':main()
