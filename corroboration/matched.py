"""A second implementation, equal observation arrays, paired task rates and model detail."""
from common import *
from priority import choose
from statistics import mean
import sys
sys.path.insert(0,str(D/'behavior'))
from expanded import expanded
from intervention import add_controls,features,cohort,pools,live

def run():
    full=add_controls(expanded(),all_sources=True)['single']
    with (D/'witness_positions.csv').open() as f:
        locked={(x['task'],x['config']):x for x in csv.DictReader(f) if x['extra']=='1'}
    modes=['priority','flat','lex','sources','no_ref','no_direct','no_cases','static']
    records=[]
    for t,m,qs,g in full:
        xs=[set(features[t][q['h']]) for q in qs]
        refs=[set(features[t][v[0]['h']]) for k,v in pools[t]['target'].items() if k!=m]
        cases=[''.join(s) for s in zip(*g[:-1])][1:]
        picks={mode:choose(xs,refs,cases,g[-1][0],g[-1][1:],mode=mode) for mode in modes}
        row=locked[t,m]
        for a,b in [('priority','priority_count_ht'),('flat','flat_countplus_ht'),('no_direct','countplus_ht'),('static','staticplus_ht')]:
            assert picks[a]==int(row[b]),(t,m,a)
        for key in ['priority_count_ptv','priority_count_ao','gate_plus_ht','gate_own_tier_ao','flat_plus_ht']:
            picks[key]=int(row[key])
        records.append((cohort[t]['repo'],t,m,qs,picks))
    labels=live.read('labels')
    rows=[]
    for r,t,m,qs,picks in records:
        rows.append((r,t,m,{k:int(labels[qs[i]['t']]) for k,i in picks.items()}))
    assert len(rows)==643 and sum(x['priority'] for r,t,m,x in rows)==344
    groups=defaultdict(list)
    for r,t,m,x in rows:groups[r,t].append(x)
    summary=[]
    for a in picks:
        change=[(r,mean(x['priority']-x[a] for x in z)) for (r,t),z in groups.items()]
        summary.append(dict(method=a,correct=sum(x[a] for r,t,m,x in rows),
                            task_pct=round(100*mean(mean(x[a] for x in z) for z in groups.values()),4),
                            wins=sum(x['priority']>x[a] for r,t,m,x in rows),
                            losses=sum(x['priority']<x[a] for r,t,m,x in rows),
                            tasks_won=sum(v>0 for r,v in change),tasks_lost=sum(v<0 for r,v in change),
                            **paired(change)))
    save('matched.csv',summary)
    by=[]
    for model in sorted({m for r,t,m,x in rows}):
        z=[x for r,t,m,x in rows if m==model]
        by.append(dict(model=model,pools=len(z),**{a:sum(x[a] for x in z) for a in picks}))
    save('matched_models.csv',by)

if __name__=='__main__':run()
