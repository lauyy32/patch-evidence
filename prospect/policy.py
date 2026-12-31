"""Selection with a finite generation and check budget. No final labels in decisions."""
import sys,json,gzip
from collections import Counter,defaultdict
from pathlib import Path
import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier
from stats24 import HERE,write
sys.path.insert(0,str(HERE.parent/'asymmetric'))
from pick import pick,ranks
from power import select

STRONG=list(range(8,16))
OTHER=list(range(8))
MIX=STRONG[:4]+OTHER[:4]


def load(path):
    with gzip.open(path) as f:
        for line in f:
            sp,r,t,z=json.loads(line)
            assert len(z)==16
            for row in z:row[2]=set(row[2])
            yield sp,r,t,z


def slate(z,idx):
    val=[i for i in idx if z[i][1]]
    pool=[z[i][2] for i in val]
    totals=Counter(e for s in pool for e in s)
    features={}
    score={}
    for i in val:
        a=z[i][2]
        others=[z[j][2] for j in val if j!=i]
        sim=[len(a&b)/max(1,len(a|b)) for b in others]
        ct=[totals[e]-1 for e in a]
        # Leave out candidate i from every vote, including the denominator.
        m=sum(map(len,others))
        t=sum(ct)
        q=sum(v*v for v in ct)
        mass2=sum(c*c for c in totals.values())-2*t-len(a)
        j=sum(sim)/max(1,len(others))
        score[i]={'j':j,'omit':q/max(1,mass2),'cover':t/max(1,m),
                  'ht':t/max(1,m+.3*(len(others)*len(a)-t))}
        features[i]=[int(i>=8)]+z[i][3]+[len(val),j,max(sim,default=0),score[i]['omit'],
            score[i]['cover'],score[i]['ht'],sum(v>0 for v in ct)/max(1,len(a)),
            len(a)*len(others)/max(m,1),sum(int(a==b) for b in others)]
    return features,score


PLANS={'best':STRONG,'other':OTHER,'mix':MIX,'six':STRONG[:6],'four':STRONG[:4],
       'mix6':STRONG[:3]+OTHER[:3]}


def model(rows):
    X=[];y=[];weights=[]
    for sp,r,t,z in rows:
        for name in ['best','other','mix','six','four','mix6']:
            feats,_=slate(z,PLANS[name])
            for i,x in feats.items():
                X.append(x)
                y.append(z[i][-1][2])
                weights.append(1/len(feats))
    return HistGradientBoostingClassifier(max_iter=90,max_leaf_nodes=9,learning_rate=.075,
                l2_regularization=2,early_stopping=False,random_state=2401).fit(X,y,sample_weight=weights)


def checks(z,order,limit,both=False):
    # A failure vetoes a candidate; lack of evidence never counts as a failed test.
    asked=[]
    rejected=set()
    for i in order[:limit]:
        asked.append(i)
        query,old=z[i][-1][:2]
        if min(query,old)<0:
            rejected.add(i)
        elif not both:
            break
    w=next((i for i in order if i not in rejected),order[0] if order else -1)
    return w,asked


def fixed(z):
    valid=[i for i in STRONG[:4] if z[i][1]]
    pool=[z[i][2] for i in valid]
    refs=[lambda i=i:z[i][2] if z[i][1] else None for i in OTHER[:4]]
    rank=ranks(pool)
    def ordered(n):
        count=Counter(e for f in refs[:n] for e in (f() or ()))
        return [valid[i] for i in sorted(range(len(valid)),key=lambda i:(
            sum(count[e]**2 for e in pool[i]),rank[i]),reverse=True)]
    full=ordered(4)
    win=full[0] if full else -1
    result={'fixed_full':(win,STRONG[:4]+(OTHER[:4] if full else []),[])}
    for rule in ['pairwise','exact']:
        w,n=select(pool,refs,rule)
        order=ordered(n)
        assert (valid[w] if valid else -1)==win==(order[0] if order else -1)
        bought=STRONG[:4]+OTHER[:n]
        result['fixed_'+rule]=(win,bought,[])
        w,asked=checks(z,order,4-n)
        result['reinvest_'+rule]=(w,bought,asked)
    assert len(result['fixed_exact'][1])<=len(result['fixed_pairwise'][1])
    for key,mode,b in [('cover','micro',0),('ht','micro',.3),('j','pair',1)]:
        w,n=pick(pool,refs,mode,b)
        assert w==pick(pool,refs,'full_'+mode,b)[0]
        result['fixed_'+key]=(valid[w] if pool else -1,STRONG[:4]+OTHER[:n],[])
    return result


def predict(rows,clf,with_fixed=True):
    from witness24 import extra,choices
    # Batch the learner. Scores for one slate never access the other slates.
    X=[]
    cache={}
    for sp,r,t,z in rows:
        for name,idx in PLANS.items():
            features,scores=slate(z,idx)
            for i,x in features.items():
                scores[i]['direct']=len(X)
                X.append(x)
            cache[t,name]=scores
    values=clf.predict_proba(X)[:,1]
    for sp,r,t,z in rows:
        out=fixed(z) if with_fixed else {}
        if with_fixed:
            out.update(extra(z))
            for n,ix in [('best8',STRONG),('mix8',MIX)]:
                for k,v in choices(z,ix,16).items():
                    out[n+'_'+k]=v
        for name,idx in PLANS.items():
            s=cache[t,name]
            for i in s:
                s[i]['direct']=float(values[s[i]['direct']])
            for kind in ['omit','cover','ht','j','direct']:
                order=sorted(s,key=lambda i:round(s[i][kind],12),reverse=True)
                a=name+'_'+kind
                out[a]=(order[0] if order else -1,idx,[])
                if len(idx)<8:
                    w,asked=checks(z,order,8-len(idx))
                    out[a+'_check']=(w,idx,asked)
            if len(idx)<8:
                # Matched information. All rules see the SAME probe results, selected by the learner.
                order=sorted(s,key=lambda i:s[i]['direct'],reverse=True)
                budget=8-len(idx)
                _,asked=checks(z,order,budget,True)
                for kind in ['omit','cover','ht','j','direct']:
                    ranked=sorted(s,key=lambda i:round(s[i][kind],12),reverse=True)
                    survivors=[i for i in ranked if i not in asked or min(z[i][-1][:2])>=0]
                    final=(survivors or ranked or [-1])[0]
                    out[name+'_'+kind+'_shared']=(final,idx,asked)
        for key,(w,bought,asked) in out.items():
            cap=16 if key.startswith(('best8_','mix8_')) else 8
            assert len(asked)+len(bought)<=cap and set(asked)<=set(bought)
            assert w<0 or w in bought
        yield sp,r,t,out


def main(folder,stage):
    dev=list(load(folder/'dev_inputs.gz'))
    if stage=='cv':
        from sklearn.model_selection import GroupKFold
        totals=Counter()
        for a,b in GroupKFold(4).split(dev,groups=[x[1] for x in dev]):
            train=[dev[i] for i in a]
            test=[dev[i] for i in b]
            for row,(_,_,t,out) in zip(test,predict(test,model(train),False)):
                for name,(i,idx,c) in out.items():
                    totals[name]+=int(i>=0 and row[-1][i][-1][2])
        for k,v in sorted(totals.items()):print(k,v)
        return
    rows=list(load(folder/'external_inputs.gz'))
    pred=[]
    for sp,r,t,out in predict(rows,model(dev)):
        pred.append(dict(task=t,repo=r,**{k:str(i)+'/'+str(len(ix))+'/'+'.'.join(map(str,c))
                                         for k,(i,ix,c) in out.items()}))
    write('predictions.csv',pred)


if __name__=='__main__':
    main(Path(sys.argv[1]),sys.argv[2])
