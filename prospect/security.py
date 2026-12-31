"""Blind archive decisions, numeric records only. No executable artifacts."""
from stats24 import *
import json,sys


def export(folder):
    def read(tag):
        return {x[2]:x for x in map(json.loads,(folder/f'pv_{tag}.jsonl').read_text().splitlines())}
    c=read('checks')
    g=read('grade')
    assert set(c)==set(g) and len(c)==1324
    rows=[]
    for key,r in sorted(c.items()):
        assert r[:8]==g[key][:8] and all(r[5:8])
        rows.append(dict(project=r[0],task=r[1],id=key,agent=r[3],slot=r[4],v1=r[8],v2=r[9],v3=r[10],post=g[key][-1]))
    write('security.csv',rows)


def evaluate():
    by=defaultdict(list)
    with open(HERE/'security.csv') as f:
        for r in csv.DictReader(f):
            by[r['project'],r['task']].append(r)
    calc=stats([k[0] for k in by])
    rows=[]
    effects=[]
    results={}
    for name in ['basic','first','any','majority','all']:
        sums=defaultdict(int)
        tasks=[]
        for group in by.values():
            y=[]
            gate=[]
            calls=[]
            for r in sorted(group,key=lambda x:(x['agent'],int(x['slot']),x['id'])):
                votes=[int(r[k]) for k in ('v1','v2','v3')]
                count=sum(votes)
                ok={'basic':1,'first':votes[0],'any':count>=1,'majority':count>=2,'all':count==3}[name]
                use={'basic':0,'first':1,'any':votes.index(1)+1 if count else 3,
                     'majority':2 if votes[0]==votes[1] else 3,
                     'all':votes.index(0)+1 if count<3 else 3}[name]
                if name=='all':assert ok==all(votes[:use])
                label=int(r['post'])
                sums['bad' if not label else 'good']+=1
                sums['fa']+=int(ok and not label)
                sums['fr']+=int(not ok and label)
                sums['calls']+=use
                y.append(label)
                gate.append(int(ok))
                calls.append(use)
            y=np.asarray(y)
            gate=np.asarray(gate)
            i=list(gate).index(1) if any(gate) else 0
            tasks.append(dict(fa=np.mean(gate*(1-y)),fr=np.mean((1-gate)*y),
                              correct=np.mean(gate==y),selected=y[i],calls=np.mean(calls)))
        approved=sums['fa']+sums['good']-sums['fr']
        rows.append(dict(rule=name,**sums,approved=approved,far=sums['fa']/sums['bad'],
                         false_share=sums['fa']/approved,good_reject=sums['fr']/sums['good'],
                         picked=sum(x['selected'] for x in tasks),tasks=len(tasks)))
        results[name]=tasks
    for ctrl in ['basic','first','any','majority']:
        for key in tasks[0]:
            vals=lambda k:np.array([r[key] for r in results[k]])*(1 if key=='calls' else 100)
            effects.append(dict(rule='all',control=ctrl,metric=key,**calc(vals('all'),vals(ctrl))))
    write('security_summary.csv',rows)
    write('security_effects.csv',effects)


if __name__=='__main__':
    if len(sys.argv)>1:export(Path(sys.argv[1]))
    evaluate()
