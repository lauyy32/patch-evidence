"""Task means, paired resampling by repository, no simulated independence of rotations."""
import csv
import gzip
import json
from collections import defaultdict
import numpy as np
from replay import HERE, SPLITS


def write(name, rows):
    with open(HERE/name,'w',encoding='utf8',newline='') as f:
        out = csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        out.writeheader()
        out.writerows(rows)


def estimate(repos):
    names, ix = np.unique(repos, return_inverse=True)
    n = len(names)
    sample = np.random.default_rng(2301).multinomial(n,[1/n]*n,size=10000).astype(float)
    nr = np.bincount(ix)
    size = sample @ nr
    def compare(a,b):
        delta = np.asarray(a) - np.asarray(b)
        d = np.round(np.bincount(ix,weights=delta),11)
        lo,hi = np.percentile((sample @ d)/size,[2.5,97.5])
        loo = min((sum(d)-d)/(len(delta)-nr))
        pt = [np.mean(a),np.mean(b),np.mean(delta),lo,hi,loo,np.mean(d/nr)]
        return dict(tasks=len(delta),repos=n,**dict(zip(
            ('value','base','delta','lo','hi','loo','repo_mean'),map(lambda x:round(float(x),6),pt))),
            wins=int(sum(d>0)),losses=int(sum(d<0)))
    return compare


def report():
    rows = defaultdict(list)
    with gzip.open(HERE/'decisions.jsonl.gz','rt') as f:
        for line in f:
            sp,t,repo,plan,pool,refs,choice,y,calls,usd = json.loads(line)
            rows[(sp,t,repo),plan].append((choice,y,calls,usd))
    effects = []
    plans = sorted({plan for _,plan in rows})
    tasks = sorted({task for task,_ in rows})
    for split, parts in [(s,[s]) for s in SPLITS]+[('transfer',SPLITS[1:]),('all',SPLITS)]:
        subset = [t for t in tasks if t[0] in parts]
        compare = estimate([t[2] for t in subset])
        for plan in plans:
            batch = [rows[t,plan] for t in subset]
            assert all(len(x)==(40 if plan=='fixed' else 5) for x in batch)
            def contrast(a,b,field=1,other=plan):
                def values(p,k):
                    return np.array([[v[field][k] for v in rows[t,p]] for t in subset])
                x,y = values(plan,a),values(other,b)
                scale = 100 if field==1 else 1
                paired = field==1 and plan==other
                effects.append(dict(split=split,plan=plan,metric=['slot','pp','calls','usd'][field],
                                    method=a,control=b if other==plan else other+'_'+b,
                                    **compare(x.mean(1)*scale,y.mean(1)*scale),
                                    fixes=int((x>y).sum()) if paired else '',
                                    harms=int((x<y).sum()) if paired else ''))
            names = list(batch[0][0][1])
            for a in names:
                if a != 'j':
                    contrast(a,'j')
                if a not in ('ht','j'):
                    contrast('ht',a)
            contrast('cover','omit')
            if plan=='fixed':
                contrast('ht_slot','j_slot')
                for field in ([2,3] if split=='paid' else [2]):
                    for a,b in [('full','ht'),('relaxed','ht'),('full','j'),('j','ht'),
                                ('full','cover'),('cover','ht'),('full','tv'),('unit','tv'),('full','sym')]:
                        contrast(a,b,field)
            else:
                if plan!='repeat':
                    for b in ('j','ht'):
                        contrast('ht',b,other='repeat')
                if split=='paid':
                    contrast('full','full',field=3,other='repeat')
    write('effects.csv',effects)


if __name__=='__main__':
    report()
