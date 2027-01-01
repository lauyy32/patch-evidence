"""Exploratory, after unblinding. No method here is a new pre-registered comparison."""
from collections import Counter, defaultdict
from math import sqrt
import sys

from grade import evaluate, publish, queues, outcome, interval
from rank import ao, ptv


def second(votes):
    """The strongest remaining witness after one arbitrary deletion, including ties."""
    first = second_best = 0.
    for value in votes:
        if value >= first:
            first, second_best = value, first
        elif value > second_best:
            second_best = value
    return second_best


def details(rows):
    by = defaultdict(list)
    for r in rows:
        by[r['task']].append(r)
    for items in by.values():
        for r in items:
            x, v = r['x'], r['val']
            other = [z for z in items if z is not r]
            y = [z['x'] for z in other]
            votes = [ao(x, z) for z in y]
            w = list(zip(votes, [z['val']['ao_mass'] for z in other]))
            n, a = max(len(y), 1), len(x)
            ct = Counter(e for z in y for e in z)
            common = sum(ct[k]>0 for k in x)
            agree = sum(ct[k]>=2 for k in x)
            total = sum(ct.values())
            p = sorted(votes+[0,0], reverse=True)
            val = v['ao_mass']
            c = max(1,total/n)
            repeated = sum(ct[k] for k in x if ct[k]>1)
            triples = sum(ct[k]*(ct[k]-1) for k in x)
            triple_denom = max(1,sum(f*(f-1) for f in ct.values()))
            hits = sum(ct[k] for k in x)
            assert second(votes) == p[1]

            # Full original 34-way scan, including simple length controls.
            initial = dict(
                long=a, relative=a/c, shared=common, endorsed=agree, nonunique=common/max(1,a),
                puremass=val*(common/max(1,a)), backed=agree/max(1,a), backmass=val*(agree/max(1,a)),
                backedsize=val*agree, geosize=val*sqrt(agree), avoidshort=val*sqrt(a/c),
                avoidlong=val*sqrt(c/max(1,a)), nearest=p[0], second=p[1], confidence=val-p[0],
                outside=val/(1+sum(z for h,z in w)/n), robust=val*p[1],
                multi=val*v['agents'], volume=val*n, corresponding=sum(ao(z,x) for z in y),
                peervote=sum(h*z for h,z in w), support=sum(h*(1+z) for h,z in w),
                corroborated=sum(h*(1+z) for h,z in w)/max(1,sum(1+z for h,z in w)),
                couple=val*v['omit'], confidence2=triples/triple_denom, triples=triples/max(1,total),
                rawshare=hits/n, recall=hits/max(1,total), cond=hits*n/max(1,total),
                evidence=val*triples/triple_denom, basis=repeated/max(1,total),
                miss=1-sum(ct[k] for k in ct if ct[k]>1 and k not in x)/max(1,total),
                replicated=repeated, consensus=repeated/max(1,a))
            assert len(initial) == 34
            v.update(initial)

            # Give the same order statistic to other kernels; isolate second-vote vs mass.
            tv = [ptv(x,z) for z in y]
            jv = [len(x&z)/max(1,len(x|z)) for z in y]
            by_agent, by_edit = defaultdict(float), defaultdict(float)
            for z,h in zip(other,votes):
                by_agent[z['agent']] = max(by_agent[z['agent']], h)
                key = frozenset(z['x'])
                by_edit[key] = max(by_edit[key], h)
            v.update(ptv_second=second(tv), j_second=second(jv), j_mass=sum(jv),
                     ptv_robust=v['ptv_mass']*second(tv), j_robust=sum(jv)*second(jv),
                     ptv_avg2=v['ptv_mean']*second(tv), j_avg2=v['j']*second(jv),
                     ao_avg2=v['ao_mean']*p[1], ao_top=val*p[0],
                     ptv_ao2=v['ptv_mass']*p[1], ao_ptv2=val*second(tv),
                     agent2=val*second(by_agent.values()), edit2=val*second(by_edit.values()))


def history(panels):
    """Additional-information arm. Only labels of OTHER projects in the same archive."""
    counts = defaultdict(Counter)
    within = defaultdict(Counter)
    for p, rows in panels.items():
        for r in rows:
            a = r['agent']
            counts[a][r['bad']] += 1
            within[p,a][r['bad']] += 1
    names = ['ao_mass','ptv_mass','omit','staged','count','cross','j','second','robust',
             'ptv_mean','ao_mean','source_mass','ptv_robust','j_robust']
    for p, rows in panels.items():
        for r in rows:
            v, a = r['val'], r['agent']
            rest = counts[a]-within[p,a]
            odds = (rest[0]+1)/(rest[1]+1)
            v['prior'] = odds
            for m in names:
                # For the extra-check peer tuple only, use a scalar surrogate.
                x = v[m] if not isinstance(v[m],tuple) else v[m][0]/3*(1+v[m][1])
                power = 2 if m in ('robust','ptv_robust','j_robust') else 1
                v['hist_'+m] = x*odds**power


def build():
    groups = queues()
    for g in ('pv','base','vpp','boot','joint'):
        for s in groups[g].values():
            details(s)
        history(groups[g])
    return groups


def repeated(groups, compiled):
    """Re-use a single bootstrap count for all settings of the same project.
    This sensitivity analysis gives each project equal weight, then averages its
    error-rate differences across the settings where it has an eligible patch.
    """
    settings = [groups[g+('_compiled' if compiled else '')] for g in ('base','vpp','boot','joint')]
    projects = sorted(set().union(*(set(s) for s in settings)))
    rows = []
    for m in ('agents','ao_mass','ptv_mean','ptv_mass','omit','j','second','ptv_robust','j_robust'):
        delta = []
        for p in projects:
            effects = []
            for pool in settings:
                if p not in pool:
                    continue
                s = pool[p]
                app = len(s)-len(s)//5
                effects.append((outcome(s,m,20)[1]-outcome(s,'robust',20)[1])/app)
            delta.append(sum(effects)/len(effects))
        rows.append(dict(compiled=int(compiled),projects=len(projects),baseline=m,
                         **interval(delta,[1]*len(delta))))
    return rows


def main():
    groups = build()
    r = evaluate(groups,focus='robust')
    more = evaluate(groups,focus='hist_ao_mass',
                    methods=['prior','ao_mass','hist_ptv_mass','hist_ao_mass','hist_robust',
                             'hist_ptv_mean','hist_j','hist_omit','hist_count'], budgets=(20,))
    r['repeated'] = repeated(groups,False)+repeated(groups,True)
    r['history'] = more['pairs']
    assert min(t['fixed'] for t in r['totals'] if t['group']=='pv' and t['pct']==20
               and not t['method'].startswith('hist_')) == 622
    publish(r,prefix='explore_',verify='--check' in sys.argv)


if __name__ == '__main__':
    main()
