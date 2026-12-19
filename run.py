"""Run from a private working directory with the licensed inputs."""
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
STUDIES = dict(HRS=2000, KHP=2000, SHARE=200, CNhh=400, CNperson=400, MX=1000)


def run(task, *args, draws=0):
    subprocess.run([sys.executable, str(HERE / (task + '.py')), *args], check=True,
                   env=dict(os.environ, B=str(draws), OPENBLAS_NUM_THREADS='1',
                            OMP_NUM_THREADS='1'))


def verify():
    import pandas as pd
    import numpy as np
    for name, rows, fields in [
        ('contrast13', 8, 'high access estimate lower upper holm'),
        ('fixed_lists', 8, 'paired_pp expanded_pp pair_lo pair_hi exp_lo exp_hi'),
        ('retention', 8, 'zero3 zero4 positive3 positive4'),
        ('share_countries', 13, 'eligible known both events paired_cases'),
        ('components', 16, 'change_pp lower95_pp upper95_pp'),
        ('switches', 192, 'estimate lower upper'),
        ('intervals', 32, 'estimate lower upper')]:
        d = pd.read_csv(name + '.csv')
        if len(d) != rows or not np.isfinite(d[fields.split()].values).all():
            raise ValueError('Missing or invalid results in ' + name)
    c = pd.read_csv('contrast13.csv')
    np.testing.assert_allclose(c.high-c.access, c.estimate, atol=1e-8)
    np.testing.assert_allclose(c.access, pd.read_csv('fixed_lists.csv').paired_pp, atol=1e-7)
    for stem in ('Fig2_core', 'FigS2', 'FigS5'):
        for ext in ('png', 'pdf', 'svg'):
            if not Path(f'{stem}.{ext}').stat().st_size:
                raise ValueError('Empty graphic')
    print('Output checks passed')


def by_study(name):
    run(name, draws=STUDIES[name])
    run('supplement', name)


def main(mode):
    if mode == 'demo':
        return run('demo')
    if Path.cwd().is_relative_to(HERE):
        raise SystemExit('Use a private directory outside the repository')
    if mode == 'verify':
        return verify()
    if mode not in ('smoke', 'full'):
        raise SystemExit('Expected demo, smoke, full or verify')
    if mode == 'smoke' and any(Path.cwd().glob('*_coverage.*')):
        raise SystemExit('Use a fresh private directory for smoke tests')
    if mode == 'full':
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(max_workers=int(os.getenv('STUDY_JOBS','1'))) as executor:
            list(executor.map(by_study, ('MX','SHARE','HRS','KHP','CNperson','CNhh')))
    else:
        for key in STUDIES:
            run(key, draws=2)
    run('assemble')
    if mode == 'full':
        run('intervals')
        run('switch')
        run('supplement', 'combine')
        run('figures')
        verify()


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv)>1 else 'demo')
