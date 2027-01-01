"""Rebuild blinded ranks; score PVBench and each DSPG-Bench setting separately."""
import csv
import functools
import gzip
import io
import json
import random
import sys
from collections import Counter, defaultdict
from itertools import groupby

import numpy as np

from rank import ROOT, D, check, data, score


def read(path):
    with path.open(encoding='utf8', newline='') as f:
        return list(csv.DictReader(f))


def pv():
    atoms = json.loads((ROOT/'recheck/support.json').read_bytes())
    rows = []
    for r in read(ROOT/'prospect/security.csv'):
        ok = all(r['v'+str(i)] == '1' for i in (1, 2, 3))
        rows.append(dict(group='extra', project=r['project'], task=r['task'], id=r['id'],
                         agent=r['agent'], x=set(atoms[r['id']][2]), eligible=ok,
                         bad=1-int(r['post'])))
    assert len(rows) == 1324 and sum(r['eligible'] for r in rows) == 973
    post = {r['id']: int(r['post']) for r in read(ROOT/'transfer/post.csv')}
    for p, t, k, a, _, _, x in json.loads((ROOT/'transfer/inputs.json').read_bytes()):
        rows.append(dict(group='basic', project=p, task=t, id=k, agent=a,
                         x=set(x), eligible=True, bad=1-post[k]))
    assert len(rows) == 1324+1553
    return rows


def dspg():
    check()
    verdicts = read(D/'labels.csv')
    labels = {r['id']: r['verdict'] for r in verdicts}
    raw = json.loads(gzip.decompress((D/'incidence.gz').read_bytes()))
    assert len(raw) == len(verdicts) == len(labels) == 1977
    assert {r[3] for r in raw} == set(labels)
    assert Counter((g, labels[k]) for g, p, t, k, a, x in raw if not x) == {('boot','fail'):2}
    assert set(labels.values()) == {'pass', 'fail', 'build'}
    rows = data()
    for r in rows:
        v = labels[r['id']]
        r.update(verdict=v, bad=int(v != 'pass'))
    return rows


def queues():
    # Independent recomputation from inputs, preserving ties and ID order.
    groups = defaultdict(dict)
    for (g,p), rows in score(pv()+dspg()).items():
        groups[g][p] = rows
    assert len(groups['basic']) == 10 and len(groups['extra']) == 9
    groups['pv'] = {**groups['extra'], **groups['basic']}
    assert len(groups['pv']) == 19
    for g in ('base', 'vpp', 'boot', 'joint'):
        assert len(groups[g]) == 45
        # Fixed scores among compiled entries; no post-verdict reranking.
        for p, rows in groups[g].items():
            ok = [r for r in rows if r['verdict'] != 'build']
            if ok:
                groups[g+'_compiled'][p] = ok
    return groups


@functools.lru_cache(None)
def draws(n):
    rng = random.Random(2401)
    weights = np.zeros((10000,n), dtype=float)
    for row in weights:
        for _ in range(n):
            row[rng.randrange(n)] += 1
    return weights


def interval(diff, size, scale=100):
    # One resampling unit is a repository, paired across the two policies.
    v = np.array(diff, dtype=float)
    d = np.array(size, dtype=float)
    w = draws(len(d))
    a, b = np.einsum('ij,j->i',w,v), np.einsum('ij,j->i',w,d)
    z = np.sort(scale*a[b>0]/b[b>0])
    loo = scale*(v.sum()-v)/(d.sum()-d)
    return dict(gain=scale*v.sum()/d.sum(), lo=z[int(.025*len(z))], hi=z[int(.975*len(z))],
                min_loo=min(loo), wins=sum(v>1e-9), losses=sum(v < -1e-9))


def outcome(rows, method, pct):
    k = len(rows)*pct//100
    seq = sorted(rows, key=lambda r: (r['val'][method], r['id']))
    fixed = sum(r['bad'] for r in seq[k:])
    threshold = seq[k]['val'][method]
    tied = [r for r in seq if r['val'][method] == threshold]
    above = [r for r in seq if r['val'][method] > threshold]
    expected = sum(r['bad'] for r in above) + (
        (len(seq)-k-len(above))*sum(r['bad'] for r in tied)/len(tied))
    return fixed, expected


def auc(rows, method):
    # Count all within-project pairs with a bad candidate ranked lower.
    wins = bad = 0
    key = lambda r: r['val'][method]
    for _, it in groupby(sorted(rows, key=key), key):
        chunk = list(it)
        b = sum(r['bad'] for r in chunk)
        wins += (len(chunk)-b)*(bad+b/2)
        bad += b
    return wins, bad*(len(rows)-bad)


def evaluate(groups, focus='ao_mass', methods=None, budgets=(10,20,30)):
    result = {k: [] for k in ['totals','pairs','auc','projects']}
    for g, panels in groups.items():
        methods_here = methods or list(next(iter(panels.values()))[0]['val'])
        repos = sorted(panels)
        sets = [panels[p] for p in repos]
        q = dict(group=g, projects=len(sets), n=sum(map(len, sets)),
                 tasks=len({r['task'] for s in sets for r in s}),
                 bad=sum(r['bad'] for s in sets for r in s))
        a = {m: np.asarray([auc(s,m) for s in sets]) for m in methods_here}
        for m, arr in a.items():
            good, total = arr.sum(axis=0)
            result['auc'].append(dict(**q, method=m, auc=good/total, focus=focus,
                **interval(a[focus][:,0]-arr[:,0], arr[:,1], 1)))
        for pct in budgets:
            app = np.array([len(s)-len(s)*pct//100 for s in sets])
            outcomes = {m: np.asarray([outcome(s,m,pct) for s in sets]) for m in methods_here}
            common = dict(**q,pct=pct,approved=app.sum())
            for m, arr in outcomes.items():
                result['totals'].append(dict(**common,method=m,fixed=int(arr[:,0].sum()),
                    expected=sum(arr[:,1])))
                if pct == 20:
                    for p, s, approved, (fixed,expected) in zip(repos,sets,app,arr):
                        result['projects'].append(dict(group=g, project=p, method=m,
                            n=len(s), bad=sum(r['bad'] for r in s), approved=approved,
                            fixed=int(fixed), expected=expected))
                for mode,i,j in [('fixed',0,0),('expected',1,1),('fixed-vs-expected',0,1)]:
                    if mode=='fixed-vs-expected' and m!='agents':
                        continue
                    d = arr[:,j]-outcomes[focus][:,i]
                    result['pairs'].append(dict(**common,focus=focus,baseline=m,ties=mode,saved=sum(d),
                        **interval(d,app)))
    return result


def publish(result, prefix='', verify=False):
    for name, rows in result.items():
        out = io.StringIO()
        writer = csv.DictWriter(out, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        for row in rows:
            writer.writerow({k:round(float(v),6) if isinstance(v,(float,np.floating)) else v
                             for k,v in row.items()})
        path = D/(prefix+name+'.csv'+('.gz' if name=='projects' else ''))
        payload = out.getvalue().encode()
        if verify:
            actual = path.read_bytes()
            if path.suffix == '.gz':
                actual = gzip.decompress(actual)
            assert actual.replace(b'\r\n',b'\n') == payload, path
        else:
            path.write_bytes(gzip.compress(payload,mtime=0) if path.suffix=='.gz' else payload)
        print('checked' if verify else 'saved',path.name,len(rows))


if __name__ == '__main__':
    result = evaluate(queues())
    index = {(r['group'],r['method'],r['pct']):r for r in result['totals']}
    for method, historical in [('ao_mass',[734,630,542]),('staged',[754,636,519])]:
        assert [index['pv',method,p]['fixed'] for p in (10,20,30)] == historical
    for r in result['pairs']:
        if r['pct']==20 and r['ties']=='fixed-vs-expected':
            print(r['group'],r['approved'],index[r['group'],'ao_mass',20]['fixed'],
                  *(round(r[k],3) for k in ['saved','gain','lo','hi','min_loo','wins','losses']))
    publish(result,verify='--check' in sys.argv)
