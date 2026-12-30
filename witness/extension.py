"""Two freshly synthesized checks per arm. This diagnostic is separate from PLAN.md."""
from pipeline import *
from types import FunctionType
import concurrent.futures as cf
ARMS=('directed','blind')
SYSTEM='deepseek-v4-flash'
def panels():
    pools=test()
    return {k:pools[k]['target'][SYSTEM] for k,_,_ in load('panels.json')}
def active():
    b=load('base19.json')
    return {k:pool for k,pool in panels().items() if 'F' in b[k]}
def freeze():
    assert not P('extension.lock').exists() and len(active())==42
    files='extension.py EXTENSION.md PROBE.md plan.lock statistics19.py production19.py production.json'
    for arm in ARMS:
        assert {p.stem for p in P(arm).glob('*.py')}==set(active())
        for k in active():
            p=P(arm,k+'.py')
            src=p.read_bytes()
            tree=ast.parse(src)
            compile(tree,str(p),'exec')
            assert ast.get_docstring(tree),p
            assert len(nodes(arm,k)) in (0,2),p
            files+=' '+p.as_posix()
    seal('extension.lock',files)
def nodes(arm,k):
    tree=ast.parse(P(arm,k+'.py').read_bytes())
    return ast.literal_eval(next(n.value for n in tree.body if isinstance(n,ast.Assign) and n.targets[0].id=='CASES'))
def launch(job):
    import execute
    arm,k,pool,image=job
    # Same locked Docker invocation, with only the card path changed.
    def route(*parts):
        if parts[0]=='cards':return P(arm,*parts[1:])
        return P(*parts)
    invoke=FunctionType(execute.launch.__code__,dict(vars(execute),P=route))
    for phase in ('base','target'):
        folder=P('ext',arm,phase)
        folder.mkdir(parents=True,exist_ok=True)
        keys=['base'] if phase=='base' else list(dict.fromkeys(a['h'] for a in pool))
        invoke(k,keys,folder,image)
        path=folder/(k+'.json')
        if not path.exists():return
        if phase=='base':
            state=execute.stable(load(path)['base'])
            if 'F' not in state or '?' in state:return
def run(image):
    check('extension.lock')
    queue=[(a,k,pool,image) for k,pool in active().items() for a in ARMS if nodes(a,k)]
    # Start both conditions together, with a deterministic order within tasks.
    queue.sort(key=lambda x:(sha(x[1]),sha(x[0]+x[1])))
    with cf.ThreadPoolExecutor(6) as executor:list(executor.map(launch,queue))
def collect_extra():
    from execute import stable
    for arm in ARMS:
        result={}
        for k,pool in panels().items():
            orig=[];obs={}
            if k in active() and nodes(arm,k):
                orig=stable(load(P('ext',arm,'base',k+'.json'))['base'])
                if 'F' in orig and '?' not in orig:
                    data=load(P('ext',arm,'target',k+'.json'))
                    assert set(data)=={a['h'] for a in pool}
                    for h,v in data.items():
                        ss=stable(v) or ['?','?']
                        assert len(ss)==2
                        obs[h]=[[s,sha(v[0][j][1])[:20],int(min(v[0][j][3],v[1][j][3])>0)] if s!='?' else ['?','?',0] for j,s in enumerate(ss)]
            result[k]=[orig,obs]
        yield arm,result
def choose(traces):
    plans0=load('plans.json')
    result={}
    for k,pool in panels().items():
        plan=plans0[k][SYSTEM]
        methods={'medoid':plan['rank'][0]}
        for arm in ARMS:
            base,obs=traces[arm][k]
            ready='F' in base and '?' not in base
            assert ready==bool(obs)
            sub=dict(plan,sets={arm:[0,1] if ready else []})
            result0=decisions(sub,[obs.get(a['h'],[]) for a in pool])
            for m in (arm,'vote_'+arm,'count_'+arm,'trace_'+arm):
                methods[m]=result0[m]
        result[k]={SYSTEM:methods}
    return result
def main(stage):
    check('design.lock');check('plan.lock')
    if stage=='freeze':freeze()
    elif stage=='run':run(sys.argv[2])
    elif stage=='predict':
        check('extension.lock')
        assert not P('extra.lock').exists()
        dump('extra_obs.json',dict(collect_extra()))
        dump('extra_picks.json',choose(load('extra_obs.json')))
        seal('extra.lock','extension.lock extra_obs.json extra_picks.json')
    elif stage=='verify':
        check('extension.lock');check('extra.lock')
        assert choose(load('extra_obs.json'))==load('extra_picks.json')
    else:raise ValueError(stage)
    print('OK',stage)
if __name__=='__main__':main(sys.argv[1])
