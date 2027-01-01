"""Cluster on repositories after averaging configurations (or runs) within task."""
from common import *
import sys
from statistics import mean
from itertools import chain

def outcomes(split,group,folder):
    pred=list(read(folder/(split+'_'+group+'.gz')))
    prior={}
    if split=='test' and group=='within':
        with (ROOT/'selection/predictions.csv').open() as f:
            for row in csv.DictReader(f):
                prior[row['task'],row['system']]={'r20_'+k:int(row[k]) for k in ('panel_point','panel_sim','simple','full')}
        assert len(pred)==len(prior)
    y={(t,c,i):ok for r,t,p in read(folder/('y_'+split+'.gz')) for c,i,ok in p}
    for v in pred:
        r,t=v['repo'],v['task']
        if group=='within':
            c=v['config']
            if prior:v.update(prior[t,c])
            scores={k:y[t,c,i] for k,i in v.items() if k not in ('repo','task','config','company','model','n','external','bank')}
        else:
            scores={k:y[t,c,v['run']] for k,c in v.items() if k not in ('repo','task','run','n')}
        yield r,t,v.get('company','mixed'),v.get('model','mixed'),scores

def summary(folder):
    rows=[]
    breakdown=[]
    for split in ('dev','test'):
        for group in ('within','mixed'):
            data=list(outcomes(split,group,folder))
            ts=defaultdict(list)
            companies=defaultdict(list)
            for r,t,c,m,x in data:
                ts[r,t].append(x)
                companies[c].append((r,t,x))
            methods=list(data[0][-1])
            main='cross_ao' if group=='within' else 'plus_ao'
            rates={k:[mean(x[k] for x in z) for z in ts.values()] for k in methods}
            for k in methods:
                a,b=rates[main],rates[k]
                rows.append(dict(split=split,group=group,projects=len({r for r,t in ts}),tasks=len(ts),pools=len(data),
                                 target=main,method=k,passed=sum(x[k] for *_,x in data),
                                 macro=round(100*mean(b),4),
                                 gains=sum(x[main]>x[k] for *_,x in data),losses=sum(x[main]<x[k] for *_,x in data),
                                 **paired([(r,i-j) for (r,t),i,j in zip(ts,a,b)])))
            if group=='within':
                for c,z in sorted(companies.items()):
                    ctr=defaultdict(list)
                    for r,t,x in z:ctr[r,t].append(x)
                    ks=['first','own_ao','ao','cross_ao','cross_ptv','cross_j','cross_ht','cross_omit']
                    breakdown.append(dict(split=split,company=c,tasks=len(ctr),pools=len(z),
                                           **{k:round(100*mean(mean(x[k] for x in g) for g in ctr.values()),3) for k in ks},
                                           **paired([(r,mean(x['cross_ao']-x['cross_ptv'] for x in g)) for (r,t),g in ctr.items()])))
    save('families.csv',breakdown)
    save('transfer.csv',rows)

if __name__=='__main__':summary(Path(sys.argv[1]))
