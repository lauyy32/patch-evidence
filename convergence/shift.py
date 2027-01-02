"""Fixed policy transfer diagnostic on published, already seen trajectories."""
from evaluate import *
import json, gzip, hashlib
def project(p):
    assert hashlib.sha256(p.read_bytes()).hexdigest()=='26809c4e7346b1ac82a616619c4d321c83ac04c9903df07dfa043d401d9422fd'
    z=json.load(gzip.open(p))['tasks']
    rows=[]
    for x in z:
        ids={};runs=[]
        for v in x['runs']:
            bag=sorted({ids.setdefault(json.dumps(a),len(ids)) for a in v['atoms']})
            runs.append([bag if v['valid'] else None,v['tier3'],int(v['resolved']),v['tokens']])
        rows.append([x['repo'].lower(),base.key(x['instance_id']),runs])
    base.compact('shift.gz',rows)
def run():
    cases=base.load('shift.gz')
    seen={r.split('/')[-1] for r,t,v in cases}
    assert len(seen)==12
    dev=[]
    for g,r,t,p in pools.pools(True):
        if r.lower().split('/')[-1] in seen:continue
        z=[v for v in p if v[0]][:8]
        dev.append((r.lower(),[v[2] if v[1] else None for v in z],[v[3] for v in z],[v[4] for v in z]))
    out=[]
    for m,v in [('ptv','aligned'),('ptv','legacy'),('ao','review1')]:
        records=[]
        for r,x,y,z in dev:
            trace=[]
            for k in sorted({min(len(x),k) for k in (2,4,8)}):
                i,c=policy.scan(policy.order(x[:k],m,v),y.__getitem__)
                trace.append((c,int(z[i]) if i>=0 else 0))
            records.append((r,trace[-1][1],trace[:-1]))
        cut=calibrate.threshold(records,.04)
        for sch in [(8,),(5,),(2,4,8)]:
            yes=harm=gain=tokens=checks=full=total=0
            for r,t,z in cases:
                xx=[set(a) if a is not None else None for a,b,c,d in z]
                def grade(i):return z[i][1]
                def select(schedule,prune):
                    return policy.decide(xx.__getitem__,grade,cut,schedule,m,v,prune)
                i,k,q=select(sch,True)
                j,l,raw=select(sch,False)
                assert (i,k)==(j,l) and set(q)<=set(raw)
                a,_,_=select((8,),False)
                f=z[a][2] if a>=0 else 0
                y=z[i][2] if i>=0 else 0
                full+=f;yes+=y;harm+=int(y<f);gain+=int(y>f)
                tokens+=sum(v0[3] for v0 in z[:k]);checks+=len(q)
                total+=sum(v0[3] for v0 in z)
            out.append(dict(kernel=m,mode=v,cal_n=len(dev),cal_repos=len({r for r,x,y,z in dev}),
                        schedule='-'.join(map(str,sch)),passed=yes,full=full,harm=harm,gain=gain,
                        tokens=tokens,read_slots=checks,saved_pct=round(100*(1-tokens/total),4)))
    base.write('shift.csv',out)
if __name__=='__main__':
    if len(sys.argv)>1:project(Path(sys.argv[1]))
    run()
