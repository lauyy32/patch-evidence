"""Retrospective priors, generation log controls and withholding votes. No archive pickle."""
from common import *
from pools import pools
import activity,numpy as np
from math import log1p
from itertools import chain

def main():
    xx=activity.load()
    cases=[]
    for sp,r,t,p in chain(pools(True),pools()):
        ids=[i for i,x in enumerate(p) if x[1]]
        a={i:p[i][2] for i in ids}
        s=scores(a)
        x=np.array([[p[i][0],*map(log1p,xx[t][i]),s[i]['ao']] for i in ids])
        y=np.array([p[i][4] for i in ids])
        reg=np.array([p[i][3] for i in ids])
        assert all(len(a[i])==xx[t][i][1] for i in ids)
        common=np.array([[len(a[i]&a[j]) if i!=j else 0 for j in ids] for i in ids])
        size=np.array([max(1,len(a[i])) for i in ids])[:,None]
        vote=common/size.T*(common/size)**.3
        cases.append((sp,x,y,reg,vote))
    tx=np.vstack([x-x.mean(axis=0) for s,x,*_ in cases if s=='dev'])
    ty=np.concatenate([y-y.mean() for s,x,y,*_ in cases if s=='dev'])
    fit={}
    for name,ids in dict(ao=[34],prior=[0,34],tokens=[0,19,34],
                         shape_log=list(range(34)),full=list(range(35))).items():
        a=tx[:,ids]
        fit[name]=(ids,np.linalg.solve(a.T@a+np.eye(len(ids)),a.T@ty))
    total=Counter()
    for sp,x,y,reg,vote in cases:
        vs={k:x[:,ids]@b for k,(ids,b) in fit.items()}
        for weight in (0,.025,.04,.05,.1,.3,1):
            vs['ao+'+str(weight)]=x[:,-1]+weight*x[:,0]
        for view,z in [('static',np.zeros_like(reg)),('old',reg)]:
            for w in (0,.5,1,1.5,2,3):
                vs['discount_'+str(w)]=vote@(1-w*(z<z.max()))/max(1,len(y)-1)
            for k,v in vs.items():
                winner=max(range(len(y)),key=lambda j:(z[j],round(float(v[j]),12)))
                total['dev' if sp=='dev' else 'external',view,k]+=int(y[winner])
    save('pilots.csv',[dict(group=s,view=v,method=k,passed=n) for (s,v,k),n in sorted(total.items())])
if __name__=='__main__':main()
