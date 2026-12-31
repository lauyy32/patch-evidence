"""All analyses use archived attempts only. Inference sees only the scheduled prefix."""
from pathlib import Path
import json,csv,sys,gzip,hashlib
from collections import defaultdict
import numpy as np
from lock import choose,categories,proof,state,F

ROOT=Path(__file__).resolve().parent
sys.path.append(str(ROOT.parent/'arbitration'))
from grade import boot,write
from run import PAID,SHARED,ordered,load,dump

def prepare(folder):
    for tag in ('paid','multi','reserve'):
        src=folder/(('spring' if tag=='paid' else tag)+'.gz')
        assert hashlib.sha256(src.read_bytes()).hexdigest()==json.loads(
            (ROOT.parent/'arbitration/predictions.lock').read_bytes())[src.name]
        d={}
        names=PAID if tag=='paid' else SHARED
        for k,t in load(src).items():
            z=ordered(t,names)
            # Relabel only within-task equality of atoms. No patch text or outcome.
            ids={}
            d[k]=[[ids.setdefault(j,len(ids)) for j in x[0][2]] if x[0][0] else None for x in z]
        dump(ROOT/(tag+'.gz'),d)

def schedule(h):
    a=sorted(range(8),key=lambda i:-h[i])
    return {'repeat':[a[0]]*5,'three':[a[0]]*3+a[1:3],'five':a[:5],'eight':a}

def replay(k,t,h,tag,y,repo):
    # Deterministic rotating order for multiple samples of one source.
    rows=[]
    for plan,sources in schedule(h).items():
        for j in range(5):
            ix=[5*i+(j+sources[:l].count(i))%5 for l,i in enumerate(sources)]
            sets=[t[b] for b in ix]
            callbacks=[lambda s=s:s for s in sets]
            hist=[h[i] for i in sources]
            out={}
            for name,prior in [('prior',hist),('plain',None)]:
                if plan=='repeat' and name=='prior':continue
                steps=[]
                for algo in ('full','unit','triangle','atoms'):
                    a,n=choose(callbacks,prior,algo)
                    out[name+'_'+algo]=(a,n)
                    assert a==out[name+'_full'][0]
                    steps.append(n)
                assert steps==sorted(steps,reverse=True)
            out['first']=(0 if sets[0] is not None else -1,1)
            for algo in ('plurality','beta','identity'):
                out[algo]=categories(sets,algo)
            assert out['identity'][0]==out['plurality'][0]
            for method,(pos,count) in out.items():
                ids=ix[:count]
                assert -1<=pos<count
                usd=sum(y['usd'][b] for b in ids) if tag=='paid' else ''
                choice=ix[pos] if pos!=-1 else -1
                rows.append([tag,k,repo,plan,j,method,choice,count,usd,
                    sum(y['tokens'][b] for b in ids),y['y'][choice] if pos!=-1 else 0,
                    int(pos!=out['identity'][0]) if method=='beta' else 0])
    return rows

def inputs(tag):
    p=ROOT.parent/'arbitration'
    pred=load(p/(tag+'_pred.gz'))
    scores=load(p/(tag+'_slots.gz'))
    data=load(ROOT/(tag+'.gz'))
    assert pred.keys()==data.keys()==scores.keys()
    for k,item in data.items():
        t=[None if x is None else frozenset(x) for x in item]
        assert [x is not None for x in t]==scores[k]['valid']
        yield k,t,pred[k]['history'],tag,scores[k],pred[k]['repo']

def run():
    rows=[];audit=[]
    for tag in ('paid','multi','reserve'):
        for args in inputs(tag):
            k,t,h,_,y,repo=args
            groups=defaultdict(list)
            for i,x in enumerate(t):
                if x is not None:groups[x].append(i)
            def conflicts(g):
                return len({y['y'][i] for i in g})>1
            clash=[g for g in groups.values() if conflicts(g)]
            same=sum(conflicts([i for i in g if i//5==a]) for g in groups.values() for a in range(8))
            audit.append(dict(group=tag,task=k,repo=repo,valid=sum(y['valid']),empty=len(groups.get(frozenset(),[])),
                repeated=sum(len(g)>1 for g in groups.values()),conflicts=len(clash),same_source_conflicts=same,
                conflicts_nonempty=sum(bool(t[g[0]]) for g in clash)))
            rows.extend(replay(*args))
        print(tag,len(rows),flush=True)
    write(ROOT/'visibility.csv',audit)
    import io
    buf=io.StringIO()
    csv.writer(buf,lineterminator='\n').writerows([['group','task','repo','plan','rotation','method','slot','calls','usd','tokens','resolved','beta_change']]+rows)
    (ROOT/'decisions.csv.gz').write_bytes(gzip.compress(buf.getvalue().encode(),mtime=0))

def summarize():
    groups=defaultdict(lambda:defaultdict(list))
    with gzip.open(ROOT/'decisions.csv.gz','rt') as f:
        for r in csv.DictReader(f):
            groups[r['group'],r['plan'],r['method']][r['task'],r['repo']].append(
                [float(r[k] or 0) for k in ('calls','usd','tokens','resolved','beta_change')])
    summary=[];effects=[];tasks=[]
    for (tag,plan,method),data in groups.items():
        if method!='first' or plan=='repeat':
            v=np.array(list(data.values()))
            assert v.shape[1:]==(5,5)
            m=v.mean((0,1))
            summary.append(dict(group=tag,plan=plan,method=method,tasks=len(data),calls=m[0],usd=m[1] if tag=='paid' else '',
                tokens=m[2],rate=m[3],stop_count=int((v[:,:,0]<(8 if plan=='eight' else 5)).sum()),changed_vs_identity=int(v[:,:,4].sum())))
        if not method.endswith('_atoms'):continue
        calc=boot([repo for k,repo in data])
        for alt in ['full','unit','triangle']:
            ref=groups[tag,plan,method.replace('atoms',alt)]
            assert list(data)==list(ref)
            diff=np.array(list(ref.values()))-np.array(list(data.values()))
            assert not diff[:,:,3].any() and (diff[:,:,:3]>=-1e-10).all()
            for idx,metric in enumerate(('calls','usd','tokens')):
                if tag!='paid' and idx==1:continue
                effects.append(dict(group=tag,plan=plan,method=method,versus=alt,metric=metric,
                                    **calc(diff[:,:,idx].mean(1))))
            if alt=='triangle':
                for (k,repo),d in zip(data,diff):
                    tasks.append(dict(group=tag,plan=plan,method=method,task=k,repo=repo,calls=d[:,0].mean(),
                        usd=d[:,1].mean() if tag=='paid' else ''))
        if plan!='repeat':
            repeat=groups[tag,'repeat','plain_full']
            assert list(data)==list(repeat)
            diff=np.array(list(data.values()))-np.array(list(repeat.values()))
            effects.append(dict(group=tag,plan=plan,method=method,versus='strong5',metric='rate',
                                **calc(diff[:,:,3].mean(1))))
    write(ROOT/'summary.csv',summary)
    write(ROOT/'effects.csv',effects)
    write(ROOT/'by_task.csv',tasks)

if __name__=='__main__':
    if len(sys.argv)>1:prepare(Path(sys.argv[1]))
    run()
    summarize()
