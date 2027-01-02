"""Offline verification from the prediction commitment, metering and held-out grades."""
from controls import extra
from live import *
import csv,io,collections,random,statistics
from itertools import combinations
fixed=['k'+str(k) for k in range(1,9)]
extended=fixed+['first_green','duplicate_green']
names=['main','unpruned']+extended
def best(choices,cost,budget,y):
    pts=[(y[a],a,a,1.) for a in choices if cost[a]<=budget]
    for a,b in combinations(choices,2):
        if cost[a]>cost[b]:a,b=b,a
        if cost[a]<budget<cost[b]:
            p=(cost[b]-budget)/(cost[b]-cost[a])
            pts.append((p*y[a]+(1-p)*y[b],a,b,p))
    return max(pts)
def read_input():
    z=rows(here/'lock.jsonl')
    ids=load(here/'eligible.json')
    pre=rows(here/'pre.jsonl')
    assert [r['id'] for r in pre]==[x['instance_id'] for x in load(here/'screen.json')]
    assert ids==[r['id'] for r in pre if r['status']=='ok']==[r['id'] for r in z]
    assert len(ids)==len(set(ids))
    for r in pre:
        if r['status']=='ok':
            assert [r[k]['code'] for k in ('oldgreen','red','green')]==[0,1,0]
            assert r['red']['attempts'][-1]['counts']['failed']>0
    extras=load(here/'extras.json')
    for r in z:
        sl=r['slots']
        assert len(sl)==8 and [s['seed'] for s in sl]==list(range(30001,30009))
        assert {s['key'] for s in sl if s['key']}==set(r['checks'])
        def g(j):return None if sl[j]['atoms'] is None else set(sl[j]['atoms'])
        def t(j):return grade(r['checks'][sl[j]['key']])
        calc=dict(main=decide(g,t,cut),**policies(g,t))
        assert json.loads(json.dumps(calc))==r['plans']
        assert calc['main'][:2]==calc['unpruned'][:2]
        assert set(calc['main'][2])<=set(calc['unpruned'][2])
        assert list(dict.fromkeys(sl[j]['key'] for j in calc['main'][2]))==r['live_keys']
        assert json.loads(json.dumps(extra(r)))==extras[r['id']]
        r['plans'].update(extras[r['id']])
    return z
def per_task(r,accept):
    sl=r['slots']
    winners={sl[j]['key'] for j,k,qs in r['plans'].values() if j>=0}
    assert set(accept)==winners
    for name in names:
        j,k,qs=r['plans'][name]
        assert j<k and all(i<k for i in qs)
        keys=set(sl[i]['key'] for i in qs)
        assert None not in keys
        checks=[r['checks'][key] for key in sorted(keys)]
        final=[accept[sl[j]['key']]] if j>=0 else []
        req=[a for s in sl[:k] for a in s['attempts']]
        tests=checks+final
        gen=sum(s['seconds'] for s in sl[:k])
        old=sum(c['seconds'] for c in checks)
        end=sum(c['seconds'] for c in final)
        assert name!='main' or abs(r['online']-gen-old)<1
        yield dict(id=r['id'],policy=name,winner=j,passed=int(bool(final) and final[0]['code']==0),
            slots=k,valid=sum(bool(s['key']) for s in sl[:k]),requests=len(req),
            prefill=sum(a.get('prompt_eval_count',0) for a in req),
            cached=sum(a.get('prompt_eval_cached_count',0) for a in req),
            output=sum(a.get('eval_count',0) for a in req),reads=len(qs),hits=len(qs)-len(keys),
            old_runs=len(keys),final_runs=len(final),retries=len(req)-k+sum(len(c['attempts'])-1 for c in tests),
            model_s=gen,old_s=old,final_s=end,pytest_s=sum(a.get('pytest',0) for c in tests for a in c['attempts']),
            pre_s=gen+old,total_s=gen+old+end)
def show(rows):
    f=io.StringIO()
    w=csv.DictWriter(f,list(rows[0]),lineterminator='\n');w.writeheader()
    for r in rows:w.writerow({k:round(v,6) if isinstance(v,float) else v for k,v in r.items()})
    return f.getvalue().encode()
def analyze(z):
    obs=rows(here/'accept.jsonl')
    assert [r['id'] for r in obs]==[r['id'] for r in z]
    assert rows(here/'evaluation.jsonl')[0]['lock']==sha((here/'lock.jsonl').read_bytes())
    task=[dict(zip(names,per_task(r,x['checks']))) for r,x in zip(z,obs)]
    repos=collections.defaultdict(list)
    for t in task:repos[t['main']['id'].rsplit('-',1)[0]].append(t)
    def sumover(ts,key):
        return {n:sum(t[n][key] for t in ts) for n in names}
    def harm(t,n):return int(t[n]['passed']<t['k8']['passed'])
    summary=[]
    for n in names:
        ss={k:sumover(task,k)[n] for k in list(task[0][n])[3:]}
        ss.update(harms=sum(harm(t,n) for t in task),
            gains=sum(t[n]['passed']>t['k8']['passed'] for t in task),
            repo_harm_pct=100*statistics.mean(statistics.mean(harm(t,n) for t in ts) for ts in repos.values()))
        summary.append(dict(policy=n,**ss))
    y=sumover(task,'passed')
    frontier=[]
    for field in ['total_s','pre_s']:
        c=sumover(task,field)
        for choices in [fixed,extended]:
            opt,a,b,p=best(choices,c,c['main'],y)
            frontier.append(dict(cost=field,controls=len(choices),budget=c['main'],a=a,b=b,p_a=p,
                spent=p*c[a]+(1-p)*c[b],expected=opt,gap=y['main']-opt))
    boot=collections.defaultdict(list)
    rng=random.Random(3017)
    for _ in range(10000):
        ts=[t for repo in rng.choices(list(repos),k=len(repos)) for t in repos[repo]]
        c=sumover(ts,'total_s');v=sumover(ts,'passed')
        for label,o in [('k8',v['k8']),('k5',v['k5']),('mixture',best(fixed,c,c['main'],v)[0])]:
            boot[label].append(100*(v['main']-o)/len(ts))
        boot['time_saved_vs_k8_pct'].append(100*(1-c['main']/c['k8']))
    ci=[dict(metric=k,lo=sorted(a)[249],hi=sorted(a)[9749]) for k,a in boot.items()]
    return {'tasks':show([r for t in task for r in t.values()]),'summary':show(summary),
            'mixtures':show(frontier),'sensitivity':show(ci)}
if __name__=='__main__':
    data=read_input()
    print('Decisions verified',len(data))
    if '--lock' not in sys.argv:
        for name,raw in analyze(data).items():
            p=here/(name+'.csv')
            if '--write' in sys.argv:p.write_bytes(raw)
            assert p.read_bytes()==raw,name
        print('Metered costs, acceptance, matched mixtures and paired resampling verified.')
