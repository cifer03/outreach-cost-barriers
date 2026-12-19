import pandas as pd,numpy as np
from scenarios import L
def read(n):return pd.read_csv('out/'+n+'.csv')
r=read('fixed').set_index('sample').loc[L]
a=read('pathways').query('capacity==20').set_index('sample').loc[L]
e=read('inference').set_index(['metric','sample'])
s=read('scenarios').query('capacity==20').set_index(['rule','sample'])
v=read('values').set_index('sample').loc[L]
c=read('cutoff').query("group=='zh'").set_index('sample').loc[L]
h=read('history').pivot(index='sample',columns='outcome',values='prior_high')
t=read('diagnostics').pivot(index='sample',columns='metric',values='estimate')
def fmt(v,n=2):
 if not np.isfinite(v):return '—'
 if abs(v)<.5*10**-n:v=0.
 return f'{v:.{n}f}'.replace('-','−')
def prob(p):return '<0.0001' if p<.0001 else f'{p:.4f}' if p<.01 else f'{p:.3f}'
def ci(k,l,n=2):
 o=e.loc[k,l];return f'{fmt(o.estimate,n)} ({fmt(o.lo,n)} to {fmt(o.hi,n)})'
def label(j):return ['USA','South Korea','SHARE','China, individual','China, household','Mexico 2012–15','Mexico 2015–18','Mexico 2018–21'][L.index(j)]
