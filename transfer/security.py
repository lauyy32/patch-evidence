"""Out of project comparisons. Marginal outcome flips at fixed effort."""
import json,csv,hashlib
from collections import defaultdict,Counter
import numpy as np
from rank26 import D,rank,write
from stats24 import stats

def score():
    queue=rank()
    assert list(csv.DictReader(open(D/'queue.csv')))==[{k:str(v) for k,v in row.items()} for row in queue]
    assert hashlib.sha256((D/'queue.csv').read_bytes()).hexdigest()==(D/'lock.txt').read_text().strip()
    grade={r['id']:int(r['post']) for r in csv.DictReader(open(D/'post.csv'))}
    assert len(grade)==len(queue)==1553
    groups=defaultdict(list)
    for r in queue:groups[r['repo']].append(r)
    systems=[n for n in queue[0] if n not in ('repo','task','id') and not n.endswith('_block')]
    rng=np.random.default_rng(2401)
    weights=rng.multinomial(10,[.1]*10,size=10000)
    out=[];effects=[];detail=[]
    for pct in [10,20,30]:
        data=defaultdict(list)
        for project,g in sorted(groups.items()):
            k=len(g)*pct//100
            bad={r['id'] for r in g if not grade[r['id']]}
            for name in systems:
                pending={r['id'] for r in g if r[name]<k}
                bs=Counter(r[name+'_block'] for r in g)
                expect=sum(min(1,max(0,(k-r[name+'_block'])/bs[r[name+'_block']])) for r in g if r['id'] in bad)
                captured=len(bad&pending)
                detail.append(dict(pct=pct,project=project,method=name,n=len(g),manual=k,wrong=len(bad),
                                   caught=captured,mean_ties=round(expect,6),approved_wrong=len(bad)-captured))
                data[name].append([len(g)-k,len(bad)-captured,len(bad)-expect,k,k-captured])
        for key,row in data.items():
            n,x,y,m,f=np.sum(row,axis=0)
            out.append(dict(pct=pct,method=key,manual=int(m),approved=int(n),false=int(x),share=round(x/n,6),
                            delayed_good=int(f),false_mean_ties=round(y,4)))
        for key in ['peer','independent','maximum','cross','ptv','omit','count','agents']:
            for base in ['agents','peer','count','omit','random','sources']:
                if base==key:continue
                for mode,idx in [('fixed',1),('mean_ties',2)]:
                    a=np.asarray(data[key]);b=np.asarray(data[base])
                    size=a[:,0]
                    diff=(b[:,idx]-a[:,idx]).round(9)
                    for weight in ['patch','project']:
                        v,w=(diff,size) if weight=='patch' else (diff/size,np.ones(len(size)))
                        delta=100*v.sum()/w.sum()
                        lo,hi=np.percentile(100*(weights@v)/(weights@w),[2.5,97.5])
                        loo=min(100*(v.sum()-v)/(w.sum()-w))
                        effects.append(dict(pct=pct,method=key,baseline=base,mode=mode,weight=weight,
                            saved=round(diff.sum(),5),delta=round(delta,5),lo=round(lo,5),hi=round(hi,5),
                            loo=round(loo,5),win=sum(diff>0),loss=sum(diff<0)))
    write(D/'safety.csv',out);write(D/'safety_effects.csv',effects);write(D/'by_project.csv',detail)
    print('projects, tasks, failures',len(groups),len(set(r['task'] for r in queue)),len(grade)-sum(grade.values()))
if __name__=='__main__':score()
