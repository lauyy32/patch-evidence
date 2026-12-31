"""After-unblinding experiment: replace rigid source-count precedence with a sum of system votes."""
from rank26 import inputs,support,D,write
from collections import defaultdict,Counter
import json,csv,numpy as np

def utility(x,y):
    hit=len(x&y)
    return hit/max(1,len(y)+.3*(len(x)-hit))

def signals(group):
    # Only the cohort known to be eligible participates in the vote.
    values=support(group)
    for i,q in enumerate(group):
        by=defaultdict(list)
        for j,p in enumerate(group):
            if i!=j:by[p['agent']].append(utility(q['atoms'],p['atoms']))
        votes=[sum(v)/len(v) for v in by.values()]
        n=len({p['agent'] for p in group})
        yield dict(agents=n,ptv=values[i]['ptv'],omit=values[i]['omit'],count=len(group),
                   summed=round(sum(votes),12),balanced=round(sum(votes)/max(1,len(votes)),12),
                   peer=(n,values[i]['cross']))

def legacy():
    db=json.loads((D.parent/'recheck/support.json').read_bytes())
    rows=defaultdict(list)
    labels={}
    for a in csv.DictReader(open(D.parent/'prospect/security.csv')):
        if a['v1']==a['v2']==a['v3']=='1':
            rows[a['project'],a['task']].append(dict(agent=a['agent'],atoms=set(db[a['id']][2]),key=a['id'],votes=3))
            labels[a['id']]=int(a['post'])
    return rows,labels

def run():
    out=[];effects=[]
    cases=[('basic',inputs(),{r['id']:int(r['post']) for r in csv.DictReader(open(D/'post.csv'))}),
           ('extra_checks',*legacy())]
    for tag,g,y in cases:
        groups=defaultdict(list)
        for (repo,t),seq in g.items():
            for q,s in zip(seq,signals(seq)):
                groups[repo].append((q['key'],1-y[q['key']],s))
        by=sorted(groups.items())
        reps=len(by)
        weights=np.random.default_rng(2401).multinomial(reps,[1/reps]*reps,size=10000)
        for pct in [10,20,30]:
            results={}
            size=np.array([len(p)-len(p)*pct//100 for r,p in by])
            for key in s:
                counts=[]
                for repo,p in by:
                    slots=len(p)*pct//100
                    order=sorted(p,key=lambda a:(a[2][key],a[0]))
                    total=Counter(a[2][key] for a in order)
                    lo={}
                    expected=0
                    for idx,(_,err,sc) in enumerate(order):
                        pos=lo.setdefault(sc[key],idx)
                        expected+=err*(1-min(1,max(0,(slots-pos)/total[sc[key]])))
                    counts.append([sum(a[1] for a in order[slots:]),expected])
                results[key]=np.array(counts)
                out.append(dict(stage=tag,pct=pct,method=key,approved=size.sum(),wrong=int(results[key][:,0].sum()),
                               expected=round(results[key][:,1].sum(),4)))
            for candidate in ['summed','balanced','ptv']:
                for base in ['agents','omit','ptv','count','peer']:
                    if base==candidate:continue
                    for j,name in enumerate(('key','expectation')):
                        dx=(results[base][:,j]-results[candidate][:,j]).round(9)
                        lo,hi=np.percentile(100*(weights@dx)/(weights@size),[2.5,97.5])
                        effects.append(dict(stage=tag,pct=pct,method=candidate,baseline=base,ties=name,
                            saved=round(dx.sum(),5),diff=round(100*dx.sum()/size.sum(),5),lo=round(lo,5),hi=round(hi,5),
                            loo=round(100*min((dx.sum()-dx)/(size.sum()-size)),5),win=sum(dx>0),loss=sum(dx<0)))
    write(D/'joint.csv',out);write(D/'joint_effects.csv',effects)
if __name__=='__main__':run()
