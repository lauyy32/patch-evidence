"""Cross-company reference transfer on the two R20 archives. No grader data required."""
from common import *
import sys
from statistics import mean

def blocks(path,split):
    for repo,t,p in read(path/('x_'+split+'.gz')):
        groups=defaultdict(list)
        for cfg,i,c,m,h,a in p:groups[cfg].append((i,c,m,h,set(a)))
        yield repo,t,groups

def calc(groups):
    for cfg,z in groups.items():
        if len({x[3] for x in z})<2:continue
        c,m=z[0][1:3]
        assert all((x[1],x[2])==(c,m) for x in z)
        first=[p[0] for k,p in groups.items() if k!=cfg]
        external=[v for v in first if v[1]!=c]
        pool={v[0]:v[4] for v in z}
        local=scores(pool)
        others={i:metrics(v,[p[4] for p in first]) for i,v in pool.items()}
        cross={i:metrics(v,[p[4] for p in external]) for i,v in pool.items()}
        d={}
        for i,v in pool.items():
            row={'first':0}
            for name in ('ao','ptv','ht','j','microJ','cover','omit'):
                row[name]=others[i][name]
                row['cross_'+name]=cross[i][name]
                row['own_'+name]=local[i][name]
                row['mix_'+name]=.5*(local[i][name]+others[i][name])
            d[i]=row
        yield dict(config=cfg,company=c,model=m,n=len(z),external=len(external),bank=len(first),
                   **{k:pick(d,k) for k in next(iter(d.values()))})

def mixed(path,split):
    """One slot per configuration per run. Estimate consensus away from the target repository."""
    bundles=[]
    history=defaultdict(list)
    for repo,t,groups in blocks(path,split):
        runs=defaultdict(dict)
        for cfg,g in groups.items():
            for i,c,m,h,a in g:runs[i][cfg]=(c,a)
        for i,g in sorted(runs.items()):
            if len(g)<2:continue
            scores0=scores({k:v for k,(c,v) in g.items()})
            off={k:metrics(v,[b for j,(f,b) in g.items() if f!=c]) for k,(c,v) in g.items()}
            for k,v in off.items():history[k].append((repo,v['ao']))
            bundles.append((repo,t,i,g,scores0,off))
    cache={}
    for repo,t,i,g,s,off in bundles:
        values={}
        for k,v in s.items():
            key=(repo,k)
            if key not in cache:
                prior=[score for r,score in history[k] if r!=repo]
                cache[key]=mean(prior) if prior else 0
            prior=cache[key]
            # One unit of historical consistency plus one unit of target-task support.
            row={'prior':prior}
            for name in ('ao','ptv','ht','j','microJ','cover','omit'):
                row[name]=v[name]
                row['cross_'+name]=off[k][name]
                row['plus_'+name]=prior+v[name]
            values[k]=row
        yield dict(repo=repo,task=t,run=i,n=len(g),**{k:pick(values,k) for k in next(iter(values.values()))})

def predict(path):
    for split in ('dev','test'):
        for group in ('within','mixed'):
            rows=([dict(repo=r,task=t,**row) for r,t,g in blocks(path,split) for row in calc(g)]
                  if group=='within' else list(mixed(path,split)))
            f=path/(split+'_'+group+'.gz')
            f.write_bytes(gzip.compress(('\n'.join(json.dumps(x,separators=(',',':')) for x in rows)+'\n').encode(),mtime=0))
            print(f,len(rows),hashlib.sha256(f.read_bytes()).hexdigest(),flush=True)

if __name__=='__main__':predict(Path(sys.argv[1]))
