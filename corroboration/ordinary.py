"""Independently replay all eligible panels. No dropping ungraded positions."""
from common import *
from pools import pools
from controller import select,ao_kernel,mass
from itertools import chain

def evaluate():
    methods=['first','j','microJ','ht','omit','cover','ptv','ao']
    rows=[]
    for sp,r,t,p in chain(pools(True),pools()):
        atoms=[x[2] if x[1] else None for x in p]
        active={i:a for i,a in enumerate(atoms) if a is not None}
        values=scores(active)
        assert values
        for i,v in values.items():
            vs=[ao_kernel(active[i],b) for j,b in active.items() if i!=j]
            v['robust']=mass(vs,True)
            for m in ('ao','ptv','j','ht'):
                v[m+'_prior']=v[m]+.04*p[i][0]
        for view,col in [('static',None),('old',3),('func',5)]:
            if view=='func' and sp not in ('24','25'):continue
            tiers=[x[col] for x in p] if col else None
            inds={k:pick(values,k,tiers) for k in methods+['robust','ao_prior','ptv_prior','j_prior','ht_prior']}
            i,calls=select(atoms,tiers.__getitem__ if col else None)
            assert i==inds['ao']
            rows.append(dict(split=sp,repo=r,task=t,view=view,n=len(active),queries=len(calls),
                             choices=','.join(str(i) for i in inds.values()),
                             **{k:int(p[i][4]==1) for k,i in inds.items()}))
    save('ordinary_rows.csv',rows)
    totals=[]
    for sp in ('all','dev','24','25','26','25+26'):
        for view in ('static','func','old'):
            chosen=[x for x in rows if x['view']==view and (
                (sp=='all' and x['split']!='dev') or (x['split'] in sp.split('+')))]
            if not chosen:continue
            for m in inds:
                diff=[(x['repo'],x['ao']-x[m]) for x in chosen]
                data=paired(diff) if sp=='all' else dict(delta=round(100*sum(v for r,v in diff)/len(chosen),4),
                                                       low='',high='',loo='')
                totals.append(dict(batch=sp,view=view,tasks=len(chosen),repos=len({x['repo'] for x in chosen}),
                                   method=m,passed=sum(x[m] for x in chosen),
                                   ao_wins=sum(v>0 for r,v in diff),ao_losses=sum(v<0 for r,v in diff),**data))
    for k,counts in dict(static=[642,687,695,696,647,642,701,707],old=[733,781,787,804,772,774,802,810],
                         func=[625,672,675,684,647,649,688,695]).items():
        assert counts==[r['passed'] for r in totals if r['batch']=='all' and r['view']==k and r['method'] in methods]
    save('ordinary.csv',totals)

if __name__=='__main__':evaluate()
