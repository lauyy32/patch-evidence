"""Learn to rank attempts within their own problem and configuration."""
import os
for name in ('OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS'):
    os.environ[name]='1'
from collections import defaultdict, Counter
from itertools import permutations
import csv, gzip, json, sys
from prepare import ROOT, META, dump
import numpy as np
from sklearn.model_selection import GroupKFold
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression

def read(name):
    with gzip.open(ROOT/(name+'.csv.gz'),'rt',encoding='utf8') as f:
        return list(csv.DictReader(f))

def groups(rows):
    pools = defaultdict(list)
    for i,r in enumerate(rows):
        pools[r['task'],r['system']].append(i)
    return list(pools.values())

def labels(rows,name):
    d={r['id']:int(r['resolved']) for r in read(name+'_y')}
    assert set(d)=={r['id'] for r in rows}
    return np.array([d[r['id']] for r in rows])

def columns(rows,arm):
    def include(k):
        if k.startswith('log_'):
            return arm in ('history','local','full','events','point','simple')
        if arm=='events':
            return False
        if k.startswith('shape_'):
            return True
        if '_out_' in k and arm not in ('panel','panel_sim','panel_point','full','point','simple'):
            return False
        if k.startswith(('sim_','near_')):
            return True
        return arm not in ('history','surface','simple','panel_sim')
    return [k for k in rows[0] if k not in META and include(k)]

def vector(rows,keys):
    return np.log1p(np.asarray([[float(r[k]) for k in keys] for r in rows],dtype=np.float64))

def pairs(rows,y=None):
    left,right,weight=[],[],[]
    pools=groups(rows)
    tasks=Counter(rows[p[0]]['task'] for p in pools)
    for p in pools:
        edges=[(i,j) for i,j in permutations(p,2) if y is None or y[i]!=y[j]]
        for i,j in edges:
            left.append(i)
            right.append(j)
            weight.append(1/(tasks[rows[i]['task']]*len(edges)))
    w=np.array(weight)
    return np.array(left),np.array(right),w/w.mean()

def model():
    return HistGradientBoostingClassifier(learning_rate=.06,max_leaf_nodes=7,min_samples_leaf=60,
                                           max_iter=75,early_stopping=False,l2_regularization=5,random_state=20)

def train(a,y,b,keys,point=False):
    x,z=vector(a,keys),vector(b,keys)
    if point:
        counts=Counter(r['task'] for r in a)
        w=np.array([1/counts[r['task']] for r in a])
        return model().fit(x,y,sample_weight=w/w.mean()).predict_proba(z)[:,1]
    i,j,w=pairs(a,y)
    u,v,_=pairs(b)
    train_delta=x[i]-x[j]
    test_delta=z[u]-z[v]
    # Scalar features with a small natural range get the same regularisation scale.
    scale=np.maximum(train_delta.std(axis=0),0.05)
    linear=LogisticRegression(C=.015,max_iter=500).fit(train_delta/scale,y[i],sample_weight=w)
    tree=model().fit(train_delta,y[i],sample_weight=w)
    score=(linear.predict_proba(test_delta/scale)[:,1]+tree.predict_proba(test_delta)[:,1])/2
    return .5+np.bincount(u,score)/np.bincount(u)/2-np.bincount(v,score)/np.bincount(v)/2

ARMS=['surface','history','events','local_edits','local','panel','simple','point','full',
      'panel_sim','panel_point']
def predict(a,y,b):
    scores={}
    for name in ARMS:
        scores[name]=train(a,y,b,columns(a,name),point=name in ('point','panel_point'))
    return decide(b,scores)

def decide(rows,scores):
    choices=[]
    for group in groups(rows):
        def val(i,k):
            return float(rows[i][k])
        def best(f):
            return max(group,key=lambda i:(round(f(i),9),val(i,'sim_in_edit'),-int(rows[i]['run'])))
        out=dict(first=group[0],medoid=best(lambda i:val(i,'sim_in_edit')),
                 shortest=best(lambda i:-val(i,'shape_size')),
                 consensus=best(lambda i:val(i,'sim_out_edit')),
                 green=best(lambda i:val(i,'log_last_green')))
        for k,v in scores.items():
            out[k]=best(lambda i:v[i])
        choices.append(out)
    return choices

def development():
    a=read('dev')
    y=labels(a,'dev')
    result={}
    for fold,(it,iv) in enumerate(GroupKFold(n_splits=4).split(a,y,[r['repo'] for r in a])):
        b=[a[i] for i in iv]
        picks=predict([a[i] for i in it],y[it],b)
        for p,g in zip(picks,groups(b)):
            r=b[g[0]]
            result[r['task'],r['system']]=dict(fold=fold,**{k:int(y[iv[v]]) for k,v in p.items()})
        print('fold',fold,len(picks),flush=True)
    assert len(result)==len(groups(a))
    summary={}
    for name in p:
        values=defaultdict(list)
        for (k,s),row in result.items():
            values[k].append(row[name])
        summary[name]={'macro':float(np.mean([np.mean(v) for v in values.values()])),
                       'passed':sum(map(sum,values.values())),
                       'by_fold':[sum(row[name] for row in result.values() if row['fold']==i) for i in range(4)]}
    print(summary)
    dump(ROOT/'development.json',summary)

def freeze():
    from outcomes import check
    check('design.lock')
    a,b=read('dev'),read('test')
    for key in ('repo','task','id'):
        assert not {r[key].lower() for r in a}&{r[key].lower() for r in b}
    assert not (ROOT/'predictions.csv').exists()
    picks=predict(a,labels(a,'dev'),b)
    with (ROOT/'predictions.csv').open('w',encoding='utf8',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['task','system',*picks[0]])
        for g,p in zip(groups(b),picks):
            r=b[g[0]]
            w.writerow([r['task'],r['system'],*[b[i]['run'] for i in p.values()]])
    support={}
    for left in ['panel','local','full']:
        for right in picks[0]:
            diff=[b[p[left]] for p in picks if p[left]!=p[right]]
            support[left+'-'+right]=[len(diff),len(set(r['task'] for r in diff)),len(set(r['repo'] for r in diff))]
    dump(ROOT/'support.json',support)
    print(support)

if __name__=='__main__':
    {'dev':development,'freeze':freeze}[sys.argv[1]]()
