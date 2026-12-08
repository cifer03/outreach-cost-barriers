"""Synthetic fixed-capacity example. No survey inputs or actual country estimates."""
import numpy as np
from sklearn.linear_model import LogisticRegression
rng=np.random.default_rng(617)
n=5000
income=rng.uniform(size=n)
poor=rng.binomial(1,.3,n)
limited=rng.binomial(1,.2,n)
ratio=rng.exponential(.07,n)*(rng.random(n)>.25)
base=np.column_stack([income,limited,poor])
extended=np.column_stack([base,np.log1p(ratio),ratio==0])
def event(logit):return rng.random(n)<1/(1+np.exp(-logit))
barrier=event(-2+poor+limited-1.5*income)
high=event(-2+.5*poor+7*ratio-income)
train=np.arange(n)<3500
def select(score):
 quota=int(np.ceil(.2*len(score)))
 threshold=np.sort(score)[-quota]
 w=(score>threshold).astype(float)
 w[score==threshold]=(quota-w.sum())/(score==threshold).sum()
 assert np.isclose(w.sum(),quota)
 return w
print('Synthetic example only. Coverage at 20% capacity')
for label,y in [('High spending',high),('Cost barrier',barrier)]:
 result=[]
 for x in [base,extended]:
  model=LogisticRegression().fit(x[train],y[train])
  w=select(model.predict_proba(x[~train])[:,1])
  result.append(100*w[y[~train]].mean())
 print(label, 'basic %.2f%%, extended %.2f%%, change %+.2f pp'%(result[0],result[1],result[1]-result[0]))
