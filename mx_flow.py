"""MHAS follow-up for the additional window without a paired spending endpoint."""
from pathlib import Path
source=Path(__file__).with_name('mx_eligibility.py').read_text()
exec(source[:source.index('waves={')])
a=wave(21)
f=wave(24)
j=(a.direct & a.age.between(60,120) & a.bar.eq(0) & a.adl.notna()
   & a.poor.notna() & a.factori.gt(0) & a.inc.gt(0) & a.oop.notna())
d=a.loc[j].assign(follow=f.bar)
pd.DataFrame([['Mexico 2021–24',len(d),d.follow.count(),np.nan]],
             columns=['setting','eligible','known','paired']).to_csv('flow_MX21.csv',index=False)
