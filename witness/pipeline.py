"""Offline stages. Preparation cannot read target results; selection cannot read labels."""
import ast,sys
from decide import *
def check(name):
    for f,h in load(name).items():
        if sha(P(f).read_bytes())!=h:raise ValueError('changed: '+f)
def seal(name,files):
    if P(name).exists():raise ValueError('already sealed')
    dump(name,{p:sha(P(p).read_bytes()) for p in files.split()})
def test():
    pools=load('pools.json')
    return {k:pools[k] for k,v in load('cohort.json').items() if v['split']=='test'}
def ids(g,mode):
    items=g['shadow'] if mode=='shadow' else [a for pool in g['target'].values() for a in pool]
    return list(dict.fromkeys(a['h'] for a in items))
def scenarios(k):
    tree=ast.parse(P('cards',k+'.py').read_bytes())
    return ast.literal_eval(next(n.value for n in tree.body if isinstance(n,ast.Assign) and n.targets[0].id=='CASES'))
def features():
    # Per-task integer coding preserves all set intersections and reveals no raw tokens.
    for k,g in test().items():
        words={};feats={}
        for h in ids(g,'target')+ids(g,'shadow'):
            b=P('diffs',h).read_bytes()
            assert sha(b)==h
            feats[h]=sorted(words.setdefault(w,len(words)) for w in sorted(extract(b.decode())))
        yield k,feats
def collect(mode):
    from execute import stable
    base=load('base19.json')
    for k,g in test().items():
        n=len(scenarios(k))
        out={}
        if 'F' in base[k] and ids(g,mode):
            data=load(P(mode,k+'.json'))
            assert set(data)==set(ids(g,mode)),k
            for h,v in data.items():
                ss=stable(v) or ['?']*n
                assert len(ss)==n
                if mode=='shadow':out[h]=ss
                else:
                    out[h]=[[s,sha(v[0][j][1])[:20],int(min(v[0][j][3],v[1][j][3])>0)] if s!='?' else ['?','?',0] for j,s in enumerate(ss)]
        yield k,out
def plans(features,pilots):
    base=load('base19.json')
    result={}
    for k,g in test().items():
        fs={h:set(values) for h,values in features[k].items()}
        cases=scenarios(k)
        result[k]={s:prepare(k,s,pool,g['shadow'],fs,pilots[k],base[k],cases) for s,pool in g['target'].items()}
    return result
def select(allplans,obs):
    picks={}
    for k,g in test().items():
        picks[k]={s:decisions(allplans[k][s],[obs[k].get(t['h'],[]) for t in pool]) for s,pool in g['target'].items()}
    for j,(k,pos,_) in enumerate(load('panels.json')):
        picks[k]['deepseek-v4-flash']['direct']=pos[load('direct'+str(j//18)+'.json')[str(j)]]
    return picks
def run(stage):
    check('design.lock')
    if stage=='plan':
        assert not P('plan.lock').exists()
        dump('pilot.json',dict(collect('shadow')))
        dump('features.json',dict(features()))
        dump('plans.json',plans(load('features.json'),load('pilot.json')))
        seal('plan.lock','pipeline.py design.lock features.json pilot.json plans.json')
    elif stage=='predict':
        check('plan.lock')
        assert not P('pred.lock').exists()
        dump('obs.json',dict(collect('target')))
        dump('picks.json',select(load('plans.json'),load('obs.json')))
        seal('pred.lock','plan.lock obs.json picks.json')
    elif stage=='verify':
        check('plan.lock');check('pred.lock')
        pp=plans(load('features.json'),load('pilot.json'))
        assert pp==load('plans.json')
        assert select(pp,load('obs.json'))==load('picks.json')
    else:raise ValueError(stage)
    print('OK',stage)
if __name__=='__main__':run(sys.argv[1])
