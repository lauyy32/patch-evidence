"""Post-unblinding tests. Fit on R24 development data only, compare both exposed samples."""
from evaluate import *
import numpy as np
from select25 import scores
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import HistGradientBoostingClassifier

def dev():
    for f in sorted((P/'inputs').glob('dev*.gz')):
        for _,r,t,z in map(json.loads,gzip.open(f)):
            order=list(range(8,16))+list(range(8))
            yield r,t,[[int(i>=8),z[i][1],z[i][2],0,z[i][5][1]] for i in order],[z[i][5][2:] for i in order]

def features(z):
    ranks=scores(z)
    sets={i:set(z[i][2]) for i in ranks}
    val={}
    for i,x in sets.items():
        a=[z[i][0],np.log1p(len(x)),*ranks[i].values()]
        for g in [1,0]:
            others=[y for j,y in sets.items() if j!=i and z[j][0]==g]
            mass=sum(map(len,others))
            overlap=sum(len(x&y) for y in others)
            counts=Counter(e for y in others for e in y)
            a.extend([len(x&counts.keys())/max(1,len(x)),overlap/max(1,mass),
                    overlap/max(1,len(others)*len(x)),max([len(x&y)/max(1,len(x|y)) for y in others] or [0]),
                    sum(x==y for y in others)/max(1,len(others)),
                    sum(1/max(1,len(y)) * len(x&y) for y in others)/max(1,len(others))])
        val[i]=np.array(a)
    return val,ranks

def fit():
    X,Y,W,U,V=[],[],[],[],[]
    for _,_,z,ys in dev():
        feats,_=features(z)
        for i,x in feats.items():
            U.append(x)
            V.append(ys[i][0])
        good=[i for i in feats if ys[i][0]]
        bad=[i for i in feats if not ys[i][0]]
        for i in good:
            for j in bad:
                d=feats[i]-feats[j]
                X.extend([d,-d])
                Y.extend([1,0])
                W.extend([1/(len(good)*len(bad))]*2)
    pair=LogisticRegression(fit_intercept=False,C=1,max_iter=500).fit(X,Y,sample_weight=W)
    point=HistGradientBoostingClassifier(max_iter=90,max_leaf_nodes=9,learning_rate=.075,
                   l2_regularization=2,early_stopping=False,random_state=2401).fit(U,V)
    return pair,point

def run(source,pair,point):
    tasks=collect(source)
    calc=stats([t[0] for t in tasks])
    summary=[]
    for arm in ['mix','strong']:
        post=[]
        for _,t,pool,y in tasks:
            ids=slates(pool)[arm]
            z=[pool[i] for i in ids]
            f,ranks=features(z)
            if f:
                for i,a,b in zip(f,pair.decision_function(list(f.values())),point.decision_function(list(f.values()))):
                    ranks[i].update(pair=a,point=b)
            post.append((z,ids,y,ranks))
        for mode,k in [('old',4),('clean',5),('static',None)]:
            vals={}
            for name in ['omit','ht','ptv','j','cover','microJ','cos','first','pair','point']:
                out=[]
                for z,ids,y,ranks in post:
                    ix=max(ranks,key=lambda i:(z[i][k] if k else 0,round(ranks[i][name],12)),default=-1)
                    out.append(100*y[ids[ix]][0] if ix>=0 else 0)
                vals[name]=out
            for name in vals:
                for baseline in ['omit','ht']:
                    summary.append(dict(arm=arm,mode=mode,method=name,baseline=baseline,passed=sum(vals[name])//100,
                                        **calc(vals[name],vals[baseline])))
    write(D/(source+'_secondary.csv'),summary)

if __name__=='__main__':
    pair,point=fit()
    for s in ['fresh','prior']:run(s,pair,point)
