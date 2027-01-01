"""Round 27. Recompute the fixed-slate experiments without the reviewer's package.

Usage from repository root:
  python -B corroboration/certificate/replay.py
  python -B corroboration/certificate/replay.py --out path/to/new/results
"""
import argparse
import csv
import gzip
import json
import os
from collections import Counter
from pathlib import Path
import sys

for k in ("OPENBLAS_NUM_THREADS","MKL_NUM_THREADS","OMP_NUM_THREADS"):
    os.environ[k] = "1"
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0,str(ROOT))
from corroboration.certificate import ao_kernel, select_with_exact_reference_stop as stop
from prospect.stats24 import stats

RULES = ("full","unit","envelope","ao")


def save(dest,name,rows):
    dest.mkdir(exist_ok=True,parents=True)
    with (dest/name).open('w',encoding='utf8',newline='') as f:
        w = csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


def dump(dest,name,rows):
    with (dest/name).open("wb") as f:
        with gzip.GzipFile(filename="",mode="wb",mtime=0,fileobj=f) as g:
            for row in rows:
                g.write((json.dumps(row,separators=(',',':'))+'\n').encode('utf8'))


def compare(cands, refs):
    choices = {}
    for rule in RULES:
        calls=[]
        def generate(i):
            calls.append(i)
            return refs[i]
        w,k,s = stop(cands, generate, len(refs), rule=rule)
        assert calls == list(range(k))
        choices[rule] = w,k,s
    assert len({z[0] for z in choices.values()}) == 1
    reference_winner = max((i for i,x in enumerate(cands) if x is not None),
                           key=lambda i:round(sum(ao_kernel(cands[i], r) for r in refs),10),
                           default=-1)
    return choices, int(choices["full"][0] != reference_winner)


def source23(split):
    def load(path):
        with gzip.open(ROOT/path) as f:
            return json.load(f)
    slots = load("arbitration/"+split+"_slots.gz")
    pred = load("arbitration/"+split+"_pred.gz")
    atoms = load("open_vote/"+split+".gz")
    assert slots.keys() == pred.keys() == atoms.keys()
    tasks=sorted(slots)
    cost = {}
    if split == "paid":
        for f in range(5):
            train = [t for t in tasks if pred[t]["fold"]!=f]
            cost[f] = [sum(slots[t]["usd"][5*s+k] for t in train for k in range(5))
                       for s in range(8)]
    for t in tasks:
        seq = list(range(8))
        if cost:
            seq.sort(key=cost[pred[t]["fold"]].__getitem__)
        data=slots[t]
        edits=[set(a) if a is not None and v else None
               for a,v in zip(atoms[t],data["valid"])]
        assert len(edits)==40
        for s in range(8):
            pool = edits[5*s:5*s+5]
            for rot in range(5):
                ids = [5*j+rot for j in seq if j!=s]
                usd = [data["usd"][i] for i in ids] if split=="paid" else [0.0]*7
                yield pred[t]["repo"], t, s, rot, pool, [edits[i] for i in ids], usd


def run23(dest):
    summary, effects, ledger = [],[],[]
    for split in ("paid","multi","reserve"):
        per_rule = {rule:[] for rule in RULES}
        projects, excluded = [],0
        for repo,t,s,rot,pool,refs,usd in source23(split):
            if all(x is None for x in pool):
                excluded+=1
                continue
            selected, mismatch = compare(pool,refs)
            projects.append(repo)
            entry = [split,repo,t,s,rot,selected["full"][0],mismatch]
            for rule,(w,k,score) in selected.items():
                price = sum(usd[:k])
                per_rule[rule].append((k,price,mismatch))
                entry.append((k,round(price,8)))
            ledger.append(entry)
        calc = stats(projects)
        for rule, vals in per_rule.items():
            calls,price,mis=map(sum,zip(*vals))
            row=dict(batch=split,rule=rule,n=len(vals),empty=excluded,repos=len(set(projects)),
                     calls=calls,mean_calls=round(calls/len(vals),6),
                     mean_ref_usd=round(price/len(vals),6) if split=="paid" else "",
                     flips=0,vendor_full_disagree=mis)
            summary.append(row)
            print(row,flush=True)
            if rule!="ao":
                for i,key in enumerate(("calls","ref_usd") if split=="paid" else ("calls",)):
                    a=[v[i] for v in vals]; b=[v[i] for v in per_rule["ao"]]
                    effects.append(dict(batch=split,base_rule=rule,metric=key,
                                        saved=round(sum(a)-sum(b),6),**calc(a,b)))
    assert len(ledger)==8730
    assert sum(r["n"]+r["empty"] for r in summary if r["rule"]=="full")==8760
    save(dest,"references.csv",summary)
    save(dest,"reference_effects.csv",effects)
    dump(dest,"references.jsonl.gz",ledger)


def source24():
    top = ROOT/"prospect"
    with (top/"identity.csv").open(encoding="utf8") as f:
        keep={r["task"]:r["repo"] for r in csv.DictReader(f) if r["reason"]=="keep"}
    test={t:z for t,r,z in map(json.loads,gzip.open(top/"outcomes.jsonl.gz"))}
    records=[]
    for path in sorted((top/"inputs").glob("external_*.gz")):
        for _,_,t,z in map(json.loads,gzip.open(path)):
            if t not in keep:continue
            candidates=[]
            for i in [*range(8,16),*range(8)]:
                _,valid,e,x,_,check=z[i]
                assert check==test[t][i][3:5]
                candidates.append((set(e) if valid else None,int(x[18]),check[1],test[t][i][5]))
            records.append((keep[t],t,candidates))
    assert len(records)==len(keep)==945
    return records


def reinvest(rows, order, free):
    tested={}
    for i in order[:free]:
        tested[i]=rows[i][2]
        if tested[i]==1: break
    return max(order,key=lambda i:tested.get(i,0),default=-1),len(tested)


def fixed_reserve(records, calc, paired, dest):
    """Spend q of twelve slots on checks from the outset. No winner constraint."""
    summary, ledger = [], []
    assert len(records) == len(paired)
    for q in range(1,5):
        counts=Counter()
        result, certified=[],[]
        for (repo,t,z),entry in zip(records,paired):
            assert entry[:3] == ["4+12",repo,t]
            original = entry[3]
            k = 12-q
            pool = [a[0] for a in z[:4]]
            refs = [a[0] for a in z[4:4+k]]
            w,n,v = stop(pool,refs.__getitem__,k,rule="full")
            ranked = sorted(v,key=lambda i:(-v[i],i))
            assert n==k and ranked[0]==w
            new,queries = reinvest(z,ranked,q)
            assert k+queries<=12
            passed = int(new>=0 and z[new][3])
            other = entry[-1][-1]
            counts.update(dict(calls=k,queries=queries,precheck_flips=int(w!=original),
                passed=passed,wins=int(passed>other),losses=int(passed<other),
                tokens=sum(a[1] for a in z[:4+k])))
            result.append(100*passed)
            certified.append(100*other)
            ledger.append([q,repo,t,original,w,new,queries,passed,other])
        row=dict(reserved=q,**counts,**calc(result,certified))
        summary.append(row)
        print(row,flush=True)
    save(dest,"fixed_reserve.csv",summary)
    dump(dest,"fixed_reserve.jsonl.gz",ledger)


def run24(dest):
    records=source24()
    effects,summary,ledger=[],[],[]
    calc=stats([repo for repo,t,z in records])
    for name,m,ids in (("4+4_same",4,range(4,8)),("4+4_cross",4,range(8,12)),
                       ("8+8",8,range(8,16)),("4+12",4,range(4,16))):
        counts={r:Counter() for r in RULES}
        passes={r:[] for r in RULES}
        for repo,t,rows in records:
            cands=[a[0] for a in rows[:m]]
            refs=[rows[i][0] for i in ids]
            selected,mismatch=compare(cands,refs)
            entry=[name,repo,t,selected["full"][0],mismatch]
            for rule,(w,k,v) in selected.items():
                ranked=sorted(v,key=lambda i:(-v[i],i))
                assert (ranked[0] if ranked else -1) == w
                new,queries=reinvest(rows,ranked,0 if rule=="full" else len(refs)-k)
                assert k+queries<=len(refs)
                passed=int(new>=0 and rows[new][3])
                passes[rule].append(100*passed)
                counts[rule].update(dict(n=1,no_slate=int(w==-1),calls=k,
                    saved=len(refs)-k,queries=queries,passed=passed,
                    tokens=sum(a[1] for a in rows[:m])+sum(rows[i][1] for i in ids[:k]),
                    tokens_saved=sum(rows[i][1] for i in ids[k:]),flips=0,
                    vendor_full_disagree=mismatch))
                entry.append((k,new,queries,passed))
            ledger.append(entry)
        for rule,c in counts.items():
            a,b=passes["ao"],passes[rule]
            row=dict(plan=name,rule=rule,**c)
            summary.append(row)
            print(row,flush=True)
            if rule!="ao":
                effects.append(dict(plan=name,base_rule=rule,
                    extra_slots=c["calls"]-counts["ao"]["calls"],
                    wins=sum(i>j for i,j in zip(a,b)),losses=sum(i<j for i,j in zip(a,b)),
                    **calc(a,b)))
    save(dest,"reinvestment.csv",summary)
    save(dest,"reinvestment_effects.csv",effects)
    dump(dest,"reinvestment.jsonl.gz",ledger)
    fixed_reserve(records,calc,[r for r in ledger if r[0]=="4+12"],dest)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=Path,default=HERE)
    dest=p.parse_args().out
    run23(dest)
    run24(dest)
