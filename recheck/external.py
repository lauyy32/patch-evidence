"""Independent R19 reconstruction. R2E is conditional on given score arrays only."""
from evaluate import D,write,stats,sys,gzip,json,hashlib,Counter
from pathlib import Path
from select25 import scores
from collections import defaultdict
import ast
import numpy as np

def witness():
    root=D.parent/'witness'
    cohort,pools,labels,features,obs,plans=[json.loads((root/(key+'.json')).read_bytes())
         for key in ('cohort','pools','labels','features','obs','plans')]
    log=defaultdict(list)
    reps={}
    for t,rec in cohort.items():
        if rec['split']!='test':continue
        reps[t]=rec['repo']
        for name,arr in pools[t]['target'].items():
            tests=plans[t][name]['sets']['all']
            s=scores([[1,1,features[t].get(a['h'],[])] for a in arr])
            def level(a):
                b=obs[t].get(a['h'])
                seq=[b[j][0] if b else '?' for j in tests]
                if 'F' in seq:return -1
                if seq and all(x=='P' for x in seq):return 2
                return int('P' in seq)
            v=list(map(level,arr))
            for key in s[0]:
                rank=sorted(s,key=lambda i:-round(s[i][key],12))
                ix=max(rank,key=v.__getitem__)
                n=next((j+1 for j,i in enumerate(rank) if v[i]==2),len(rank)) if tests else 0
                assert max(rank[:max(1,n)],key=v.__getitem__)==ix
                log[key].append([t,int(labels[arr[ix]['t']]),n,len(rank) if tests else 0])
    calc=stats(list(reps.values()))
    def macro(rows):
        groups=defaultdict(list)
        for t,y,*_ in rows:groups[t].append(y)
        return [100*np.mean(groups[t]) for t in reps]
    out=[]
    for key,v in log.items():
        for base in ['j','omit']:
            out.append(dict(method=key,baseline=base,pools=len(v),passed=sum(r[1] for r in v),
                calls=sum(r[2] for r in v),full=sum(r[3] for r in v),**calc(macro(v),macro(log[base]))))
    write(D/'witness.csv',out)

def convert(file):
    import pyarrow.parquet as pq
    assert hashlib.sha256(Path(file).read_bytes()).hexdigest()=='06508358ee10c270b2b93cd8886f6ee7acd8951fa4a1d5a3b588a14b3707ca16'
    rows=[]
    for r in pq.read_table(file).to_pylist():
        fields=[ast.literal_eval(r[x]) for x in ['gt_rewards','regression_rates','p2p_rates','mean_predicted_rewards','avg_yes_prob','predicted_rewards']]
        g,reg,p,m,y,pr=fields
        ids=sorted(range(len(g)),key=lambda i:-y[i])
        top=ids[:max(3,len(g)//2)]
        best=max((reg[i],m[i],y[i]) for i in top)
        hybrid=np.mean([g[i] for i in top if (reg[i],m[i],y[i])==best])
        rows.append([r['Unnamed: 0'].split('.')[-1].rsplit('-',1)[0],len(g),len(top),hybrid,
              len(set(p))>1,max(reg)>p[0],p[0],len(pr[0])>1,[[i,g[i],reg[i],m[i],y[i]] for i in ids]])
    from prepare import save
    save('r2e.gz',rows)

def r2e():
    rows=list(map(json.loads,gzip.open(D/'r2e.gz')))
    vals=defaultdict(list)
    calls=Counter()
    for repo,n,limit,h,_,_,cut,has,items in rows:
        # Comparator from the handoff. Original order breaks any remaining tie.
        score=lambda a:(a[2]>=cut,a[3],a[2],a[4])
        top=items[:4]
        exact=max(top,key=score)
        lazy=[]
        for a in top if has else items:
            lazy.append(a)
            if a[2]>=cut and (not has or a[3]>=10):break
        original=max(lazy,key=score) if has else (lazy[-1] if lazy[-1][2]>=cut else max(lazy,key=lambda a:(a[2],a[4])))
        # Given MPR, a lower MPR can never beat a qualified higher one.
        # Finish each equal-MPR block to preserve both tie breakers.
        seen=[]
        for m in sorted({a[3] for a in top},reverse=True):
            seen.extend(a for a in top if a[3]==m)
            if any(a[2]>=cut for a in seen):break
        w=max(seen,key=score)
        assert w[0]==exact[0]
        for method,y,c in [('hybrid',h,limit),('fixed',exact[1],4),('original',original[1],len(lazy)),('block',w[1],len(seen))]:
            vals[method].append(100*y)
            calls[method]+=c
    calc=stats([r[0] for r in rows])
    out=[dict(method=k,calls=calls[k],varying=sum(r[4] for r in rows),exceeds=sum(r[5] for r in rows),
              **calc(v,vals['hybrid'])) for k,v in vals.items()]
    write(D/'r2e.csv',out)
if __name__=='__main__':
    if len(sys.argv)>1:convert(sys.argv[1])
    witness()
    r2e()
