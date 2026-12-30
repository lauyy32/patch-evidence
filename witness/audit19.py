"""Pre-outcome checks of adjudication, serialization and production overlap."""
from pipeline import *
import extension
def numerically_equal(x,y):
    if type(x) in (float,int) and type(y) in (float,int):return x==y
    if type(x)!=type(y):return False
    if type(x)==dict:return x.keys()==y.keys() and all(numerically_equal(x[k],y[k]) for k in x)
    if type(x)==list:return len(x)==len(y) and all(numerically_equal(a,b) for a,b in zip(x,y))
    return x==y
def local():
    from execute import stable,valid
    numerical={}
    for stage in ('base','shadow','target'):
        counters=Counter()
        for k in test():
            f=P(stage,k+'.json')
            if not f.exists():continue
            for h,v in load(f).items():
                counters['inputs']+=1
                if not valid(v):
                    if isinstance(v,dict):counters['apply_unknown']+=1
                    elif any(isinstance(a,dict) and a.get('error')=='timeout' for a in v):counters['timeout']+=1
                    else:counters['process_unknown']+=1
                    continue
                ss=stable(v)
                counters['some_known']+=any(s!='?' for s in ss)
                counters['fully_known']+=all(s!='?' for s in ss)
                counters['some_hit_both']+=any(a[3] and b[3] for a,b in zip(*v))
                for j,(a,b) in enumerate(zip(*v)):
                    counters[ss[j]]+=1
                    counters['order_disagreement']+=a[:3]!=b[:3]
                    if ss[j]=='F' and numerically_equal(json.loads(a[1]),json.loads(a[2])):
                        numerical.setdefault(k,{}).setdefault(h,[]).append([j,a[1],a[2]])
        yield stage,dict(counters)
    yield 'numeric',numerical
def strict_vote(plan,obs):
    order=plan['rank']
    js=plan['sets']['guide']
    complete=[i for i in order if all(obs[i][j][0]!='?' for j in js)]
    rows={i:tuple(obs[i][j][1] for j in js) for i in complete}
    counts=Counter(rows.values())
    return max(complete,key=lambda i:counts[rows[i]]) if complete else order[0]
def alternative(audit):
    images=load('production.json')
    pp=load('plans.json');obs=load('obs.json');pilots=load('pilot.json')
    fs=load('features.json');base=load('base19.json')
    for k,g in test().items():
        values={h:set(r) for h,r in fs[k].items()}
        im=images.get(k,{})
        common={im.get(h) for h in ids(g,'target')}-{None}
        shadow=[a for a in g['shadow'] if im.get(a['h']) not in common]
        corrections=audit['numeric'].get(k,{})
        orig=base[k][:]
        data=json.loads(json.dumps(obs[k]));ps=json.loads(json.dumps(pilots[k]))
        for h,items in corrections.items():
            for j,a,b in items:
                assert numerically_equal(json.loads(a),json.loads(b)) and a!=b
                if h=='base':orig[j]='P'
                elif h in ps:ps[h][j]='P'
                else:
                    assert data[h][j][:2]==['F',sha(a)[:20]]
                    data[h][j][:2]=['P',sha(b)[:20]]
        results={}
        for s,pool in g['target'].items():
            cases=scenarios(k)
            clean=prepare(k,s,pool,shadow,values,pilots[k],base[k],cases)
            numeric=prepare(k,s,pool,g['shadow'],values,ps,orig,cases)
            raw=[obs[k].get(a['h'],[]) for a in pool]
            normalized=decisions(numeric,[data.get(a['h'],[]) for a in pool])
            results[s]=dict(no_duplicate=decisions(clean,raw)['guide'],
                  numeric=normalized['guide'],numeric_split=normalized['split'],
                  numeric_count=normalized['count_guide'],numeric_all=normalized['all'],
                  complete_vote=strict_vote(pp[k][s],raw))
        yield k,results
def run_audit():
    run('verify');extension.main('verify')
    assert not P('audit.lock').exists()
    report=dict(local())
    dump('execution.json',report)
    dump('sensitivity.json',dict(alternative(report)))
    seal('audit.lock','audit19.py execution.json sensitivity.json pred.lock extra.lock')
    print({k:v for k,v in report.items() if k!='numeric'})
    print('Numeric:',[(k,len(v)) for k,v in report['numeric'].items()])
if __name__=='__main__':run_audit()
