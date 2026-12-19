from scenarios import *
rows=[]
for label,ids in M.items():
 for file in ids:
  d=np.load('new'+file+'.npz');f=d['f']>0
  mass=d['w']*d['y'];r=d['r'];g=d['g'];p=d['p'][0]
  a=np.zeros((2,len(p)))
  for h in np.unique(g):
   j=g==h;k=np.ceil(.2*j.sum())
   a[:,j]=[take(x[j],k) for x in [p,2*f-r]]
  vals=100*a@np.array([mass,mass*f,mass*(~f)]).T/mass.sum()
  rows.append([label,file,*vals[:,0],*(vals[0,1:]-vals[1,1:])])
df=pd.DataFrame(rows,columns='sample part S3 priority limited independent'.split())
df.to_csv('out/values_parts.csv',index=False)
u=df.groupby('sample').mean(numeric_only=True).loc[L]
assert np.allclose(u.S3-u.priority,u.limited+u.independent)
u['equal']=u.S3-u.priority
u['double']=u.equal+u.limited
u['threshold']=-u.independent/u.limited
print(u.round(3));u.to_csv('out/values.csv')
