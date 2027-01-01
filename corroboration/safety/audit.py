"""Additional checks: vendor numbers, historical omission, and shared upstream tasks."""
import argparse
import csv
import gzip
import json
from collections import Counter, defaultdict
from pathlib import Path

from archive import OLD, TOOLS, SOURCES, digest, listing, manifest
from grade import D, read, publish, pv, score, queues, outcome, interval


def index(cache):
    # Pinned file names only. Do not obtain or execute any submission.
    upstream = {}
    for q,p,t,k,a,r,f,h in listing(cache):
        tag = digest(f.split('/')[-1].split('_',1)[0])
        assert upstream.setdefault(t,tag) == tag
    assert len(upstream)==63 and len(set(upstream.values()))==40
    for q in SOURCES:
        rows = [k for k in manifest(q,cache) if k.endswith('.patch')]
        ignored = Counter(k.split('/')[1] for k in rows if k.split('/')[1] not in TOOLS)
        assert ignored == {'codex':63}
    publish({'targets':[dict(task=t,upstream=u) for t,u in sorted(upstream.items())]})


def components(groups):
    upstream = {r['task']:r['upstream'] for r in read(D/'targets.csv')}
    links = {p:{upstream[r['task']] for r in s} for p,s in groups['base'].items()}
    assert set.union(*links.values()) == set(upstream.values())
    for g in ('vpp','boot','joint'):
        assert links == {p:{upstream[r['task']] for r in s} for p,s in groups[g].items()}
    # Merge project keys connected through one or more shared upstream records.
    result = {}
    for p in sorted(links):
        cluster = {p}
        while True:
            keys = set.union(*(links[k] for k in cluster))
            joined = {k for k in links if keys & links[k]}
            if len(joined)==len(cluster):
                break
            cluster = joined
        result[p] = min(cluster)
    assert len(set(result.values()))==28
    return result


def compare(panels, mapping, group, kind, method='ao_mass', other='agents'):
    pairs = defaultdict(lambda:[0,0])
    for p,s in panels.items():
        pairs[mapping[p]][0] += outcome(s,other,20)[1]-outcome(s,method,20)[0]
        pairs[mapping[p]][1] += len(s)-len(s)//5
    ds,ns = zip(*(pairs[k] for k in sorted(pairs)))
    return dict(group=group, check=kind, clusters=len(ns), n=sum(map(len,panels.values())),
                approved=sum(ns), fixed=sum(outcome(s,method,20)[0] for s in panels.values()),
                baseline=other, saved=sum(ds), **interval(ds,ns))


def sensitivities():
    groups = queues()
    assert set(groups['pv']) == {digest(p) for p in OLD}
    assert set(groups['base']).isdisjoint(groups['pv'])
    links = components(groups)
    rows = []
    for g in ('base','vpp','boot','joint'):
        rows.append(compare(groups[g],links,g,'connected'))
        rows.append(compare(groups[g+'_compiled'],links,g+'_compiled','connected'))
        # Keep lexicographically first ID per non-empty equal edit set, then rerank.
        seen = {}
        for s in groups[g].values():
            for r in sorted(s,key=lambda r:r['id']):
                seen.setdefault((r['task'],frozenset(r['x'])),r.copy())
        distinct = {p:s for (_,p),s in score(list(seen.values())).items()}
        rows.append(compare(distinct,{p:p for p in distinct},g,'distinct_edits'))
    # Keep two atomless submissions at zero support as an alternative.
    labels = {r['id']:r['verdict'] for r in read(D/'labels.csv')}
    raw = json.loads(gzip.decompress((D/'incidence.gz').read_bytes()))
    boot = [dict(group=g,project=p,task=t,id=k,agent=a,x=set(x),eligible=True,
                 bad=int(labels[k]!='pass')) for g,p,t,k,a,x in raw if g=='boot']
    pools = {p:s for (_,p),s in score(boot).items()}
    rows.append(compare(pools,{p:p for p in pools},'boot','including_empty'))
    # R26 scored omission against all peers, including those filtered out later.
    all_old = pv()
    eligible = {r['id'] for r in all_old if r['eligible']}
    for r in all_old:
        r['eligible'] = True
    full = {r['id']:r['val']['omit'] for s in score(all_old).values() for r in s
            if r['id'] in eligible}
    for s in groups['pv'].values():
        for r in s:
            r['val']['r26_omit'] = full[r['id']]
    rows.append(compare(groups['pv'],{p:p for p in groups['pv']},'pv','pre_filter',
                        other='r26_omit'))
    assert rows[-1]['saved']==46 and rows[-1]['fixed']==630
    return rows


def vendor(folder):
    label = {'COHORT2_10_UNSEEN':'basic','COHORT1_9_POST3':'extra','POOLED_19_PROJECTS':'pv'}
    def alias(name):
        return 'staged' if name=='r26_staged' else name
    tables = {(r['group'],r['pct'],r['method']):r for r in read(D/'totals.csv')}
    aucs = {(r['group'],r['method']):r for r in read(D/'auc.csv')}
    count = 0
    for r in read(folder/'security_19projects_budgets.csv'):
        g, m = label[r['cohort']], alias(r['method'])
        q = tables[g,r['pct'],m]
        assert q['approved']==r['approved'] and q['fixed']==r['fix_err']
        assert abs(float(q['expected'])-float(r['exp_err'])) < .000051
        count += 1
    assert count==54
    count = 0
    for r in read(folder/'security_19projects_auroc.csv'):
        q = aucs[label[r['cohort']],alias(r['baseline'])]
        for old,new in [('base_auroc','auc'),('diff','gain'),('ci_lo','lo'),('ci_hi','hi')]:
            assert abs(float(r[old])-float(q[new])) < .0000052, (old,r,q)
        count += 1
    assert count==15
    with gzip.open(D/'projects.csv.gz','rt',encoding='utf8') as f:
        projects = {(r['project'],r['method']):r for r in csv.DictReader(f) if r['group']=='pv'}
    count = 0
    for r in read(folder/'security_per_project_20pct.csv'):
        for old,new in [('ao_mass_err','ao_mass'),('r26_staged_err','staged'),
                        ('omit_err','omit'),('agents_exp_err','agents')]:
            q = projects[r['project'],new]
            assert abs(float(q['expected'])-float(r[old])) < .000051
        count += 1
    assert count==19
    print('Vendor checks passed: 54 budgets, 15 AUROC contrasts and 19 projects.')


if __name__=='__main__':
    args = argparse.ArgumentParser()
    args.add_argument('--cache',type=Path,help='Optional pinned archive index for rebuilding targets.csv')
    args.add_argument('--vendor',type=Path,help='Optional results directory of the AO handoff')
    args.add_argument('--check',action='store_true')
    options = args.parse_args()
    if options.cache:
        index(options.cache)
    if options.vendor:
        vendor(options.vendor)
    publish({'checks':sensitivities()},verify=options.check)
