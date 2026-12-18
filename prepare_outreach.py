"""Construct private arrays from the licensed survey files alone."""
from pathlib import Path
import pickle,sys
import numpy as np
import pandas as pd
from supplement import load_inputs,weights
from scipy.stats import rankdata


def save(label,p,w,y,b,r,f,groups,sx):
    group=np.full(len(y),-1,int)
    for k,(ix,_) in enumerate(groups):
        assert (group[ix]<0).all()
        group[ix]=k
    assert (group>=0).all() and np.isfinite([*p,w,r,f]).all()
    np.savez('new'+label+'.npz',p=p,w=w,y=y,b=b,r=r,f=f,g=group,sx=np.asarray(sx,float))


def mexico(m):
    tests=m.tests
    idx=[t.index.get_level_values(0) for t in tests]
    keys=pd.Index(np.unique(np.concatenate(idx)))
    D=[]
    for t,k in zip(tests,idx):
        data=t[['age','inc','poor','adl','log','zero','factori','observed','fold','bar','bur']].to_numpy(float)
        assert np.isfinite(data[:,:9]).all() and (t.inc>0).all()
        D.append((data,keys.get_indexer(k)))
        cols=['age','rank','poor','adl','log','zero']
        p=m.score(t[cols],t.observed.astype(int),t.factori,t[cols])
        v=t.factori.to_numpy()/np.maximum(p,.01)
        t['w']=np.minimum(v,np.quantile(v[t.observed],.99))*t.observed
    first=tests[0].loc[tests[0].observed]
    for i,t in enumerate(tests):
        pred=np.empty((5,len(t)))
        for h in range(5):
            train=first[first.fold!=h]
            test=t.fold==h
            for j in range(4):
                cols=['rank','adl','poor']+(['log','zero'] if j%2 else [])
                target=train.bar.gt(0) if j<2 else train.bur.gt(.1)
                pred[j,test]=m.score(train[cols],target.astype(int),train.w,t.loc[test,cols])
        pred[4]=t.ratio
        save('MX'+str(i),pred,t.w.to_numpy(),t.bar.gt(0).to_numpy(),t.bur.gt(.1).to_numpy(),t['rank'].to_numpy(),t.adl.to_numpy(),[(np.arange(len(t)),None)],t.sex)
    return len(keys),D


def panels(key,m):
    past=[]
    for i,(X,R,ok,y,alive,g,groups,fold,b) in enumerate(m.D):
        if key in ('KHP','SHARE'):
            frame=m.data[i][2]
            assert frame.func.notna().all() and frame.srh.between(1,5).all()
            sx=m.K[int(m.data[i][0])].loc[frame.index,'SEX'] if key=='KHP' else m.frames.xs(i+1,level=1).loc[frame.index,'gender']
        else:
            assert m.d.adl.notna().all() and m.d.srh.between(1,5).all()
            sx=m.d.female.astype(int)+1 if key=='HRS' else m.d.ragender
        assert np.isfinite(X).all() and np.isfinite(R).all()
        x=X.copy()
        for j,_ in groups:
            x[j,1]=m.rank(X[j,1],np.ones(len(j)))
        w=weights(m,R,ok,alive,groups)
        pack=x,w,y,b,fold
        if key=='KHP':
            train=[np.concatenate(z) for z in zip(*past)] if past else None
            past.append(pack)
            if not i:continue
        else:train=pack
        xx,ww,yy,bb,tt=train
        p=np.empty((5,len(y)))
        for h in np.unique(fold):
            tr=(tt!=h)&(ww>0)
            for j in range(4):
                end=4+2*(j%2)
                target=yy if j<2 else bb[:,0]
                p[j,fold==h]=x[fold==h,:end]@m.fit(xx[tr,:end],target[tr].astype(float),ww[tr])
        p[4]=X[:,4]
        save(key+str(i),p,w,y,b[:,0],x[:,1],x[:,2],groups,sx)
    return m.N,m.D


if __name__=='__main__':
    root=Path('func')
    root.mkdir(exist_ok=True)
    for k in sys.argv[1:]:
        m=load_inputs(k)
        result=mexico(m) if k=='MX' else panels(k,m)
        with open(root/(k+'.pkl'),'wb') as f:pickle.dump(result,f)
        print('Prepared',k,flush=True)
