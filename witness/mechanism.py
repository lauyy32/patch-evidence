"""Pair-generation endpoints and descriptive decomposition, separate from primary grading."""
from pipeline import *
from extension import panels,SYSTEM,ARMS
from grade import table
from diagnosis import flags,attainable
from statistics19 import _Draws
from fractions import Fraction
import os
def paired(values,d):
    repos=sorted({d[k]['repo'] for k in values})
    sizes=Counter(d[k]['repo'] for k in values)
    counts=Counter()
    for k,(a,b) in values.items():counts[d[k]['repo']]+=int(a)-int(b)
    interval=_Draws([sizes[r] for r in repos]).interval([counts[r] for r in repos],1)
    n=len(values);net=sum(counts.values())
    return dict(n=n,repo_n=len(repos),directed=sum(int(a) for a,b in values.values()),
        blind=sum(int(b) for a,b in values.values()),only_directed=sum(int(a and not b) for a,b in values.values()),
        only_blind=sum(int(b and not a) for a,b in values.values()),positive=sum(counts[r]>0 for r in repos),
        negative=sum(counts[r]<0 for r in repos),delta=net/n,lo95=interval[0],hi95=interval[1],
        loo_min=min((net-counts[r])/(n-sizes[r]) for r in repos))
def comparisons():
    picks=load('picks.json');d=load('cohort.json')
    ext=load('extra_obs.json');extra=load('extra_picks.json')
    y=load('labels.json')
    records=[]
    for k,pool in panels().items():
        old=picks[k][SYSTEM]['medoid']
        labels=[y[a['t']] for a in pool]
        for arm in ARMS:
            base,obs=ext[arm][k]
            rows=[obs.get(a['h'],[]) for a in pool]
            js=[0,1] if obs else []
            signals=flags(rows,js,old,labels)
            contrasts=[(a,b) for i in range(len(pool)) if i!=old for j in js
                       for a,b in [(rows[old][j],rows[i][j])] if '?' not in (a[0],b[0]) and a[1]!=b[1]]
            assert bool(contrasts)==bool(signals['contrast'])
            changes=extra[k][SYSTEM][arm]
            records.append(dict(task=k,repo=d[k]['repo'],arm=arm,ready=int(bool(obs)),
                contrast=signals['contrast'],either_trace=int(any(a[2] or b[2] for a,b in contrasts)),
                both_traces=int(any(a[2] and b[2] for a,b in contrasts)),
                different_verdict=int(any(a[0]!=b[0] for a,b in contrasts)),
                prior_F_alt_P=signals['directed'],certified=int(signals['certified']>0),
                accepted=int(labels[changes]),rescued=int(not labels[old] and labels[changes]),
                lost=int(labels[old] and not labels[changes])))
    grouped={(r['task'],r['arm']):r for r in records}
    metrics=[]
    for col in list(records[0])[3:]:
        values={k:tuple(grouped[k,a][col] for a in ARMS) for k in panels()}
        metrics.append({'endpoint':col,**paired(values,d)})
    return table(records),table(metrics)
def capacity():
    picks=load('picks.json');pp=load('plans.json');obs=load('obs.json')
    y=load('labels.json');base=load('base19.json')
    out=[]
    for k,g in test().items():
        for s,pool in g['target'].items():
            old=picks[k][s]['medoid']
            labels=[y[a['t']] for a in pool]
            rows=[obs[k].get(a['h'],[]) for a in pool]
            js=pp[k][s]['sets']
            exact=attainable(pp[k][s],rows,labels,base[k])
            f=flags(rows,js['guide'],old,labels)
            bank=flags(rows,js['all'],old,labels)
            if not labels[old] and any(labels):
                stage=('no tests' if not js['guide'] else 'no observed winning contrast' if not f['observable_win']
                   else 'no winning F to P' if not f['directed_win'] else 'no winning full pass' if not f['certified_win']
                   else 'other certified choice' if not labels[picks[k][s]['guide']] else 'rescued')
            else:stage='prior passed' if labels[old] else 'no winner'
            out.append(dict(task=k,system=s,stage=stage,winning_contrast_bank=bank['observable_win'],
                winning_direction_bank=bank['directed_win'],winning_contrast_pair=f['observable_win'],
                winning_direction_pair=f['directed_win'],eligible_win=f['certified_win'],
                best_pair=exact['best_pair'],pools_on_task=len(g['target'])))
    return table(out)
def main(write):
    os.chdir(P(__file__).resolve().parent)
    check('results.lock')
    observations,summary=comparisons()
    for f,b in [('generation.csv',observations),('generation_effects.csv',summary),('capacity.csv',capacity())]:
        if write:
            with P(f).open('xb') as stream:stream.write(b)
        else:assert P(f).read_bytes()==b
    print('OK generation contrasts and capacity')
if __name__=='__main__':main(sys.argv[1:] == ['write'])
