"""Check private extended outputs without loading executable pickle caches."""
import numpy as np
import pandas as pd

def table(name, n):
    frame = pd.read_csv(name + '.csv')
    if len(frame) != n:
        raise ValueError(f'Unexpected row count in {name}')
    return frame

def close(a, b):
    np.testing.assert_allclose(a, b, rtol=1e-9, atol=1e-8, equal_nan=False)

counts = table('counts', 14)
close(counts.paired, counts.barrierOnly + counts.highOnly + counts.both + counts.neither)
close(counts.barrier, counts.barrierOnly + counts.both)
close(counts.high, counts.highOnly + counts.both)
table('equity', 1920)
table('subgroups', 3360)
table('parts', 1302)
results = table('results', 744)
model = results[results.capacity == 20].set_index(['sample', 'rule'])
order = ['US','KR','EU','CNp','CNh','MX12','MX15','MX18']
core = table('contrast13', 8)
for target, a, b, column in [('barrier','S4','S3','access'),('high','S6','S5','high')]:
    close([model.loc[(s,a),target]-model.loc[(s,b),target] for s in order], core[column])
close(table('func/validation',240).delta, 0)
for name, n in [('coverage',576),('contrasts',840)]:
    f = table('func/'+name,n)
    close(f.B, np.where(f['sample']=='EU',500,1000))
    if not np.isfinite(f.estimate).all():
        raise ValueError(name)
close(table('MX_tests',60).reps, 3000)
table('MX_allocation',12)
age = table('age_sex',8)
close(age.draws, [1000,1000,200,400,400,1000,1000,1000])
close(age.gap0,core.estimate)
close(age.gap1-age.gap0,age.paired_change)
close(table('higher_need',8).draws,200)
t = table('thresholds',60).pivot(index=['study','capacity'],columns='contrast',values='estimate')
for value in ('10','25'):
    close(t.gapSPL-t['gap'+value],t['SPL-'+value])
y = table('HRS_yield85',2)
close(y.S3-y.S2,y.difference)
print('Extended checks passed')
keys = ['HRS','KHP','SHARE','CNperson','CNhh','MX']
flow = pd.concat([table('flow_'+key,3 if key=='MX' else 1) for key in keys+['MX21']])
lists = pd.concat([table('list_'+key,9 if key=='MX' else 3) for key in keys])
if not ((flow.known<=flow.eligible).all() and (flow.paired.dropna()<=flow.known[flow.paired.notna()]).all()):
    raise ValueError('Invalid follow-up counts')
if not lists[['S3','S4']].apply(lambda x:x.between(0,100)).all().all():
    raise ValueError('Invalid retention')
print('Flow and list checks passed')
near = table('near_capacity',24)
close(near[near.capacity==20].set_index('setting').gain.loc[core.label],core.access)

# The early 200-draw analysis above does not replace final Section H.
final=table('out/fixed',8)
close(final.n,2000)
section_h=table('out/inference',68)
close(section_h.loc[section_h.family==12,'valid'],np.full(12,2000))
if section_h.holm68.isna().any() or section_h.holm12.notna().sum()!=12:
    raise ValueError('Missing adjusted tests')
from pathlib import Path
for stem in ('Fig2','art/Fig4','art/FigS6','art/FigS7'):
    for ext in ('png','pdf','svg'):
        if not Path(f'{stem}.{ext}').stat().st_size:
            raise ValueError('Empty figure: '+stem)
print('Final Section H and figure checks passed')
