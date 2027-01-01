"""Exploratory. Hold out every run and task of the target repository together."""
from report import *
import numpy as np
K=['ao','ptv','j','ht','omit','sct','spectral']
def project():
    out=[]
    for r,t,l,i,rows in load('longtail.gz'):
        z=[v for v in rows if v[3]]
        xs=[set(v[5]) for v in z]
        a=scores(xs)
        n=len(z);union=set.union(*xs)
        ct=Counter(e for x in xs for e in x)
        scale=max(1,sum(map(len,xs))/n)
        pool=[]
        for j,(v,x) in enumerate(zip(z,xs)):
            peers=[u for u in range(n) if u!=j]
            hit=[len(x&xs[u]) for u in peers]
            support=[ct[e]-1 for e in x]
            # Separate private edits, weak replication and broadly supported edits.
            bins=[sum(1 for s in support if s==0),sum(1 for s in support if s==1),
                  sum(1 for s in support if 2<=s<n//2),sum(1 for s in support if s>=n//2)]
            f=[math.log1p(len(x)),len(x)/scale,int(not x)]
            b=[v/scale for v in bins]+[v/max(1,len(x)) for v in bins]
            for u in [0,1]:
                h=[s/max(1,len(x) if u else len(xs[k])) for s,k in zip(hit,peers)]
                b.extend([max(h),mean(h),min(h)])
            # Lookup table of pairwise evidence per peer. Missing peers are neutral.
            rel={z[k][1]:round(2*s/max(1,len(x)+len(xs[k])),5) for k,s in zip(peers,hit)}
            api=[v[6][j] for j in (1,2,3)]+v[7][:3]
            arr=[a[j][m] for m in K]+[v[6][0]]+f+api+b
            pool.append([v[0],v[1],[round(w,6) for w in arr],rel])
        out.append(pool)
    for j in range(3):compact('matrix%d.gz'%j,out[j::3])
def fit():
    y={x['id']:int(x['solved']=='1') for x in table('solved.csv.gz')}
    names=sorted({x['model'] for x in table('solved.csv.gz')})
    meta=table('longtail_lock.csv.gz')[::2]
    data=[x for t in zip(*(load('matrix%d.gz'%j) for j in range(3))) for x in t]
    assert len(data)==len(meta)
    rows=[];indices=[]
    for item,pool in zip(meta,data):
        start=len(rows)
        for k,m,f,rel in pool:
            rows.append(f+[float(m==a) for a in names]+[rel.get(a,0) for a in names]+[y[k]])
        indices.append(slice(start,len(rows)))
    x=np.array(rows,float)
    for sl in indices:x[sl]-=x[sl].mean(axis=0)
    per=defaultdict(list)
    for j,item in enumerate(meta):per[item['repo']].append(j)
    full=x.T@x
    p=list(range(31,42));edge=list(range(42,53))
    assert x.shape[1]==54
    core=list(range(11));interface=list(range(11,17));freq=list(range(17,31))
    methods={'prior':p,'prior_size':p+[8,9,10],'prior_words':p+core,'prior_interface':p+core+interface,
        'prior_support':p+core+freq,'no_id':core+interface+freq,
        'support':p+core+interface+freq,'source_edges':p+core+edge,
        'contrast':p+core+interface+freq+edge}
    methods.update({'prior_'+m:p+[i] for i,m in enumerate(K)})
    groups=defaultdict(list);lock=[]
    for repo,idx in sorted(per.items()):
        hold=np.vstack([x[indices[j]] for j in idx])
        a=full-hold.T@hold
        beta={}
        for tag,cols in methods.items():
            # Weighted ridge on centered contrasts. All unordered within-pool pairs,
            # each pair has weight 1/n. Normalize by training-column energy.
            gram=a[np.ix_(cols,cols)]
            beta[tag]=np.linalg.solve(gram+.05*np.diag(gram.diagonal())+1e-6*np.eye(len(cols)),a[cols,-1])
        for j in idx:
            row=meta[j];z=data[j];sl=indices[j]
            picks={m:z[np.argmax(np.round(x[sl,:][:,cols]@beta[m],9))][0] for m,cols in methods.items()}
            picks.update({'fixed_'+k:row[k] for k in ['ao','api_ao','words_ao','omit','sct']})
            lock.append(dict(repo=repo,task=row['task'],run=row['run'],**picks))
            groups[repo].append({k:y[v] for k,v in picks.items()})
    write('contrast_lock.csv.gz',lock)
    write('contrast.csv',[compare(groups,'contrast',m) for m in picks])
if __name__=='__main__':
    if '--project' in sys.argv:project()
    fit()
