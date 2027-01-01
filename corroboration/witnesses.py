"""Transfer issue-probe observations across systems. The reward is only read by grade()."""
from common import *
from statistics import mean
import sys

def tier(s):
    return -1 if 'F' in s else 2 if s and set(s)=={'P'} else int('P' in s)

def load(name):
    return json.loads((ROOT/'witness'/(name+'.json')).read_bytes())

def problems(more=False):
    orig=load('obs')
    pools=load('pools')
    atoms=load('features')
    base=load('base19')
    extra=defaultdict(dict)
    if more:
        for filename in ('supplement.json','expanded.json'):
            for v in json.loads((D/'behavior'/filename).read_bytes())['runs']:
                t=v['task']
                base_a=extra[t].get('base')
                extra[t].update(v['observations'])
                if base_a is not None:
                    extra[t]['base']=''.join(a if a==b else '?' for a,b in zip(base_a,extra[t]['base']))
    for t,meta in load('cohort').items():
        if meta['split']!='test':continue
        groups=pools[t]['target']
        for k,choices in groups.items():
            j=load_plans[t][k]['sets']['all']
            def view(q):
                h=q['h']
                s=''.join(orig[t][h][i][0] for i in j) if h in orig[t] else '?'*len(j)
                add=extra[t].get(h,'?'*len(extra[t].get('base','')))
                return set(atoms[t][h]),s+add
            bank=[view(z[0]) for m,z in groups.items() if k!=m]
            xs=[view(q) for q in choices]
            before=''.join(base[t][i] for i in j)+extra[t].get('base','')
            yield meta['repo'],t,k,choices,xs,bank,before

load_plans=load('plans')

def decisions(xs,bank,before):
    tiers=[tier(s) for a,s in xs]
    order=list(range(len(xs)))
    choices={}
    tests=[j for j,y in enumerate(before) if y=='F' and
           any(s[j]=='P' for _,s in bank) and any(s[j]=='F' for _,s in bank)]
    def gain(s):
        return sum((s[j]=='P')-(s[j]=='F') for j in tests)
    best=max((tier(s) for a,s in bank),default=-1)
    for group,refs in [('own',xs),('all',bank),('pass',[(a,s) for a,s in bank if tier(s)==best]),
                       ('fail',[(a,s) for a,s in bank if tier(s)<best])]:
        if not refs:refs=bank
        vals=[metrics(a,[b for j,(b,u) in enumerate(refs) if group!='own' or i!=j]) for i,(a,s) in enumerate(xs)]
        for key in ['ao','ptv','j','ht','omit','microJ']:
            z=[round(v[key],12) for v in vals]
            if group=='own':local=vals
            if group=='all':allvals=vals
            if group=='pass':passed=vals
            if group=='fail':
                # Reward support specific to the best observed group.
                z=[round(2*p[key]-f[key],12) for p,f in zip(passed,vals)]
            for tag,level in [('static',[0]*len(xs)),('tier',tiers),
                              ('count',[s.count('P') for _,s in xs]),
                              ('transfer',[gain(s) for _,s in xs])]:
                choices[group+'_'+tag+'_'+key]=max(order,key=lambda i:(level[i],z[i]))
            if group=='fail':
                # Keep own-configuration evidence, then mix independent, observed reference votes.
                for rule in ('plus','selected','residual','contrast'):
                    combined=[]
                    for a,b,c,d in zip(local,allvals,passed,vals):
                        if not any(tier(s)<best for _,s in bank):d=c
                        shifts=dict(plus=b[key],selected=c[key],residual=c[key]-b[key],contrast=c[key]-d[key])
                        combined.append(round(a[key]+shifts[rule],12))
                    choices[rule+'_'+key]=max(order,key=lambda i:(tiers[i],combined[i]))
                    if rule=='plus':
                        choices['countplus_'+key]=max(order,key=lambda i:(xs[i][1].count('P'),combined[i]))
                        choices['staticplus_'+key]=max(order,key=combined.__getitem__)
    return choices

def grade(more=False):
    data=[]
    cards={x['task']:x['observations'] for f in ['diagnostic','interfaces']
           for x in json.loads((D/'behavior'/(f+'.json')).read_bytes())}
    for r,t,k,qs,xs,bank,before in problems(more):
        out=decisions(xs,bank,before)
        z=cards.get(t,{})
        merged=decisions([(a,s+z.get(q['h'],'')) for (a,s),q in zip(xs,qs)],bank,'')
        out.update({'flat_'+name:i for name,i in merged.items() if name.startswith(('plus_','countplus_'))})
        gate={name:i for name,i in out.items() if name.startswith(('own_tier_','selected_','plus_','pass_tier_'))}
        if t in cards:
            z=cards[t]
            assert 'F' in z['base'] and '?' not in z['base']
            if any(tier(z[q['h']])==2 for q in qs):
                alt=decisions([(v,z[q['h']]) for (v,s),q in zip(xs,qs)],bank,'')
                gate={name:alt[name] for name in gate}
        out.update({'gate_'+name:i for name,i in gate.items()})
        for key in ['ht','ptv','ao','j','omit','microJ']:
            out['priority_count_'+key]=(gate['plus_'+key] if any(tier(z.get(q['h'],''))==2 for q in qs)
                                         else out['countplus_'+key])
        data.append((r,t,k,qs,out))
    y=load('labels')
    by=defaultdict(list)
    for r,t,k,qs,d in data:by[r,t].append({name:int(y[qs[i]['t']]) for name,i in d.items()})
    assert len(data)==643 and len(by)==55
    rates={k:[mean(x[k] for x in z) for z in by.values()] for k in data[0][-1]}
    returning=[]
    for k,v in rates.items():
        returning.append(dict(method=k,passed=sum(x[k] for rows in by.values() for x in rows),macro=round(100*mean(v),4)))
    print(sorted(returning,key=lambda x:-x['macro'])[:4])
    return data,by,rates,returning

def study():
    table=[]
    effects=[]
    positions=[]
    for more in (False,True):
        data,by,rates,rows=grade(more)
        table.extend(dict(extra=int(more),**row) for row in rows)
        methods=['own_static_ao','staticplus_ht','own_tier_ao','plus_ht','countplus_ht',
                 'flat_plus_ht','flat_countplus_ht','gate_own_tier_ao','gate_own_tier_ht',
                 'gate_plus_ao','gate_plus_ptv','gate_plus_ht','gate_plus_j','gate_plus_omit',
                 'gate_selected_ht','priority_count_ht','priority_count_ao','priority_count_ptv']
        for r,t,k,qs,d in data:
            positions.append(dict(extra=int(more),repo=r,task=t,config=k,**{key:d[key] for key in methods}))
        for target in ['gate_plus_ht','priority_count_ht']:
            for name in methods:
                effects.append(dict(extra=int(more),target=target,baseline=name,
                               **paired([(r,a-b) for (r,t),a,b in zip(by,rates[target],rates[name])])))
        for name in ('own_static_ao','own_tier_ao','own_tier_ptv','own_tier_ht','pass_tier_ht',
                     'all_tier_ht','plus_ht','selected_ptv','selected_ao'):
            effects.append(dict(extra=int(more),target='selected_ht',baseline=name,
                         **paired([(r,a-b) for (r,t),a,b in zip(by,rates['selected_ht'],rates[name])])))
        for name in ('own_static_ao','own_tier_ht','selected_ht','gate_own_tier_ht','gate_own_tier_ptv',
                     'gate_own_tier_ao','gate_plus_ht','gate_pass_tier_ht','gate_selected_ao','gate_selected_ptv'):
            effects.append(dict(extra=int(more),target='gate_selected_ht',baseline=name,
                         **paired([(r,a-b) for (r,t),a,b in zip(by,rates['gate_selected_ht'],rates[name])])))
    save('witnesses.csv',table)
    save('witness_effects.csv',effects)
    save('witness_positions.csv',positions)

if __name__=='__main__':study()
