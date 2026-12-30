"""Descriptive decomposition of the locked decisions, including infeasible oracles."""
from pipeline import *
from itertools import combinations
from fractions import Fraction
import extension
import csv,io
def table(rows):
    stream=io.StringIO()
    w=csv.DictWriter(stream,fieldnames=rows[0].keys(),lineterminator='\n')
    w.writeheader();w.writerows(rows)
    return stream.getvalue().encode()
def flags(rows,js,prior,y):
    def contrast(i,j):
        u,v=rows[prior][j],rows[i][j]
        return u[0]!='?' and v[0]!='?' and u[1]!=v[1]
    def witness(i,j):
        return contrast(i,j) and rows[prior][j][0]=='F' and rows[i][j][0]=='P'
    changed=[i for i in range(len(y)) if i!=prior]
    known=[i for i in changed if any(contrast(i,j) for j in js)]
    oriented=[i for i in known if any(witness(i,j) for j in js)]
    cert=[i for i in oriented if all(rows[i][j][0]=='P' for j in js)]
    return dict(contrast=int(bool(known)),directed=int(bool(oriented)),certified=len(cert),
                observable_win=int(any(y[i] for i in known)),
                directed_win=int(any(y[i] for i in oriented)),certified_win=int(any(y[i] for i in cert)))
def attainable(plan,rows,y,base):
    js=plan['sets']['all'];old=plan['rank'][0]
    pairs=[pair for pair in combinations(js,2) if any(base[j]=='F' for j in pair)]
    choices=[decisions(dict(plan,sets={'pair':pair}),rows)['pair'] for pair in pairs] or [old]
    return dict(pairs=len(pairs),reachable_choices=len(set(choices)),outcomes=len({y[i] for i in choices}),
                best_pair=int(any(y[i] for i in choices)),worst_pair=int(all(y[i] for i in choices)),
                uniform_pair=str(Fraction(sum(y[i] for i in choices),len(choices))))
def diagnose(y):
    obs=load('obs.json');base=load('base19.json');pp=load('plans.json')
    picks=load('picks.json');d=load('cohort.json')
    extra=load('extra_picks.json');xt=load('extra_obs.json')
    detail=[];certs=[];extension_rows=[]
    for k,g in test().items():
        for s,pool in g['target'].items():
            plan=pp[k][s];choices=picks[k][s]
            old=choices['medoid'];new=choices['guide']
            rows=[obs[k].get(a['h'],[]) for a in pool]
            labels=[y[a['t']] for a in pool]
            sets=plan['sets'];js=sets['guide']
            title=dict(task=k,repo=d[k]['repo'],system=s)
            r=dict(**title,choices=len(pool),resolved=sum(labels),prior=old,guide=new,prior_y=int(labels[old]),guide_y=int(labels[new]),
                   prior_rank_of_guide=plan['rank'].index(new)+1,observed=len(js),rescued=int(labels[new] and not labels[old]),
                   lost=int(labels[old] and not labels[new]),switch=int(old!=new))
            for m in ('first','split','count_guide','vote_guide','trace_guide','all'):
                r[m+'_sets_changed']=int(set(js)!=set(sets.get(m,js)))
                r[m+'_changed']=int(new!=choices[m])
                r[m+'_y']=int(labels[choices[m]])
            for name in ('guide','all'):
                r.update({name+'_'+f:v for f,v in flags(rows,sets[name],old,labels).items()})
            assert r['switch']==int(r['guide_certified']>0)
            r.update(attainable(plan,rows,labels,base[k]))
            detail.append(r)
            if old!=new:
                for j in js:
                    u,v=rows[old][j],rows[new][j]
                    assert v[0]=='P'
                    certs.append(dict(**title,case=j,old_hash=pool[old]['h'],new_hash=pool[new]['h'],
                        base=base[k][j],old=u[0],new=v[0],old_obs=u[1],new_obs=v[1],
                        old_hit=u[2],new_hit=v[2],delta=int(labels[new])-int(labels[old])))
            if s==extension.SYSTEM:
                ext=extra[k][s]
                for arm in extension.ARMS:
                    b,observed=xt[arm][k]
                    generated=len(extension.nodes(arm,k)) if 'F' in base[k] else 0
                    xr=[observed.get(a['h'],[]) for a in pool]
                    z=ext[arm]
                    diagnostics=flags(xr,[0,1] if observed else [],old,labels)
                    assert bool(diagnostics['certified'])==(old!=z)
                    extension_rows.append(dict(**title,arm=arm,generated=generated,base=''.join(b),executed=len(observed),
                       old=old,selected=z,prior_y=int(labels[old]),selected_y=int(labels[z]),direct_y=int(labels[choices['direct']]),
                       original_y=int(labels[new]),**diagnostics))
    return {'pools.csv':table(detail),'witnesses.csv':table(certs),'extension.csv':table(extension_rows)}
