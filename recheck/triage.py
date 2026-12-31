"""Exploratory review allocation. Fix the manual workload within each project."""
import csv,json,sys
from collections import Counter,defaultdict
from select25 import D
sys.path.insert(0,str(D.parent/'prospect'))
from stats24 import stats,write
from approval import support

def run():
    db=json.loads((D/'support.json').read_bytes())
    groups=defaultdict(list)
    for r in csv.DictReader(open(D.parent/'prospect/security.csv')):
        model,_,atoms=db[r['id']]
        groups[r['project'],r['task']].append(dict(agent=r['agent'],slot=int(r['slot']),key=r['id'],
            family=model,atoms=set(atoms),votes=sum(int(r['v'+str(i)]) for i in range(1,4)),y=int(r['post'])))
    pools=defaultdict(list)
    diagnostic=Counter()
    for (r,t),g in groups.items():
        vals=support(g)
        ok=[i for i,a in enumerate(g) if a['votes']==3]
        if not ok:continue
        flags=[g[i]['y'] for i in ok]
        category='good' if min(flags) else 'bad' if not max(flags) else 'mixed'
        diagnostic[category]+=1
        diagnostic[category+'_errors']+=len(flags)-sum(flags)
        sources={(g[i]['family'],g[i]['agent']) for i in ok}
        for i in ok:
            v=vals[i]
            x=g[i]
            rank=dict(peer=(len({a for m,a in sources}),v['cross']),random=0,count=len(ok),sources=len(sources),rate=len(ok)/len(g),
                      agents=len({a for m,a in sources}),cross=v['cross'],omit=v['omit'],
                      ht=v['ht'],agreement=sum(q['votes'] for q in g)/(3*len(g)),
                      diversity=len({frozenset(g[j]['atoms']) for j in ok}))
            pools[r].append((x['key'],1-x['y'],rank))
    print(diagnostic)
    data=[]
    effects=[]
    full=[]
    calc=stats(sorted(pools))
    for pct in [10,20,30]:
        by=defaultdict(list)
        for r,p in sorted(pools.items()):
            k=len(p)*pct//100
            for name in p[0][2]:
                seq=sorted(p,key=lambda q:(q[2][name],q[0]))
                found=sum(a[1] for a in seq[:k])
                expected=0
                left=k
                for val in sorted({a[2][name] for a in seq}):
                    group=[y for _,y,v in seq if v[name]==val]
                    expected+=min(left,len(group))*sum(group)/len(group)
                    left=max(0,left-len(group))
                by[name].append((len(p),k,found,expected,sum(y for _,y,_ in p)))
                full.append(dict(project=r,pct=pct,method=name,n=len(p),review=k,errors=by[name][-1][-1],
                                 intercepted=found,mean_ties=round(expected,5)))
        for name,v in by.items():
            n,k,found,e,total=map(sum,zip(*v))
            data.append(dict(percent=pct,method=name,n=n,manual=k,caught=found,errors=total-found,
                             rejected_good=k-found,expected_errors=round(total-e,5),
                             false_share=round((total-found)/(n-k),6)))
            for other in ['random','omit','count','agents','cross']:
                effects.append(dict(percent=pct,method=name,baseline=other,
                                **calc([100*a[3]/(a[0]-a[1]) for a in v],
                                       [100*a[3]/(a[0]-a[1]) for a in by[other]])))
    write(D/'triage.csv',data)
    write(D/'triage_projects.csv',full)
    write(D/'triage_effects.csv',effects)

if __name__=='__main__':run()
