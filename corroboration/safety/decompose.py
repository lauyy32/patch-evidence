"""Post-hoc identity: weighted error reductions from allocating and ranking reviews."""
from collections import Counter, defaultdict
import sys

from grade import interval, outcome, publish
from explore import build


def parts(rows, method, pct):
    k = len(rows)*pct//100
    def key(m):
        return lambda r:(r['val'][m],r['id'])
    selected = sorted(rows,key=key(method))[:k]
    quota = Counter(r['task'] for r in selected)
    tasks = defaultdict(list)
    for r in rows:
        tasks[r['task']].append(r)
    mix = sum(sum(r['bad'] for r in s)*(len(s)-quota[t])/len(s) for t,s in tasks.items())
    def fixed(m):
        return sum(r['bad'] for t,s in tasks.items() for r in sorted(s,key=key(m))[quota[t]:])
    _, agents = outcome(rows,'agents',pct)
    actual = fixed(method)
    assert actual == outcome(rows,method,pct)[0]
    # The two terms add exactly to the primary contrast for this project.
    assert abs((agents-mix)+(mix-actual)-(agents-actual)) < 1.e-9
    control = 'ptv_mass' if method=='ao_mass' else 'ptv_robust'
    avg = 'ao_mean' if method=='ao_mass' else 'ao_avg2'
    return dict(agents_minus_actual=agents-actual, allocation=agents-mix,
                within_task=mix-actual, ptv_same_quota=fixed(control)-actual,
                mean_same_quota=fixed(avg)-actual,
                ptv_quota_shift=outcome(rows,control,pct)[0]-fixed(control))


def main():
    groups = build()
    effects = []
    for g,panels in groups.items():
        repos = sorted(panels)
        single = sum(len({r['task'] for r in s})==1 for s in panels.values())
        for method in ('ao_mass','robust'):
            for pct in (10,20,30):
                app = [len(panels[p])-len(panels[p])*pct//100 for p in repos]
                rows = [parts(panels[p],method,pct) for p in repos]
                for term in rows[0]:
                    ds = [r[term] for r in rows]
                    effects.append(dict(group=g, projects=len(panels),single=single,
                                        pct=pct,method=method,term=term,approved=sum(app),
                                        saved=sum(ds),**interval(ds,app)))
    publish({'mechanism':effects},verify='--check' in sys.argv)


if __name__=='__main__':
    main()
