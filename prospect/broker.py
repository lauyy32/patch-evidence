"""Prepare disjoint views of archived executions; only explicit per-test events are queries."""
import re, json, sys, gzip, tarfile
from collections import defaultdict, Counter
from pathlib import Path
from ingest import sha,HERE
TAGS=['iter2','combo2']
RESULT=re.compile(r'^(PASSED|FAILED|ERROR) (\S+::.+?)(?: - .*)?$',re.M)


def groups(folder):
    by=defaultdict(lambda:defaultdict(list))
    clock={}
    for g in folder.glob('clock_*.gz'):
        for l in gzip.open(g):
            k,dt,f,p=json.loads(l)
            clock[k]=(dt,f,p)
    allrows=Counter()
    for tag in TAGS:
        for g in sorted(folder.glob(tag+'-*.gz')):
            for l in gzip.open(g):
                sp,repo,t,base,source,k,idx,ok,edits,x=json.loads(l)
                assert tag==source and len(x)==33
                allrows[tag]+=1
                by[sp,repo,t,base][tag].append((idx,k,ok,edits,x,clock[k][0]))
    assert [allrows[k] for k in TAGS]==[23139,27787],allrows
    both={key:{g:sorted(v[g]) for g in TAGS} for key,v in by.items() if len(v)==2}
    n=next(b for b in [8,6,4] if sum(key[0]=='external' and min(map(len,v.values()))>=b for key,v in both.items())>=150)
    print('budget',n,'shared',len(both),'all',len(by))
    kept={}
    for key,z in sorted(both.items()):
        if min(map(len,z.values()))<n:continue
        kept[key]=[v for g in TAGS for v in z[g][:n]]
    assert len(set(k[2] for k in kept))==len(kept)
    print('kept',Counter(k[0] for k in kept),Counter(s for s,r in set((k[0],k[1]) for k in kept)))
    return n,kept,clock


def evidence(j,f,p):
    # Hold out at least one repair assertion. Never use aggregate grader fields for the probe.
    seen={}
    for status,test in RESULT.findall(j.get('output') or ''):
        h=sha(test.strip())[:20]
        seen[h]=min(seen.get(h,1),int(status=='PASSED'))
    chosen=set(f[:1] if len(f)>1 else [])
    retained=set(f)-chosen
    old=set(p)-set(f)
    def outcome(keys):
        if any(seen.get(k)==0 for k in keys):return -1
        return int(bool(keys) and all(seen.get(k)==1 for k in keys))
    return [outcome(chosen),outcome(old),outcome(retained),len(retained)]


def export(folder,stage):
    assert stage in ('dev','external','final')
    n,kept,clock=groups(folder)
    if stage=='final':
        assert (HERE/'predictions.csv').exists()
    keys={r[1]:k for k,v in kept.items() if (k[0]=='external')==(stage!='dev') for r in v}
    grades={}
    for tag in TAGS:
        with tarfile.open(folder/tag/'rewards.tar.gz','r|gz') as z:
            for m in z:
                if not m.isfile() or not m.name.endswith('_rewards.json'):continue
                k=sha(m.name[:-len('_rewards.json')])
                if k not in keys:continue
                j=json.load(z.extractfile(m))
                _,f,p=clock[k]
                query,old,held,count=evidence(j,f,p)
                # Separate permission for outcome export. No total or count from the grader as an input.
                if stage=='external':
                    grades[k]=[query,old]
                else:
                    grades[k]=[query,old,int(j['resolved']),held,count,round(j.get('reward_eval_time') or 0,3),1]
    print('matched',len(grades),'/',len(keys))
    if stage=='final':
        with (folder/'final.json').open('w') as f:json.dump(grades,f)
        return
    with gzip.open(folder/(stage+'_inputs.gz'),'wt') as f:
        for key,items in kept.items():
            if (key[0]=='external')!=(stage=='external'):continue
            ids={}
            out=[]
            for idx,k,ok,edits,x,dt in items:
                e=[ids.setdefault(a,len(ids)) for a in edits]
                outs=grades.get(k,[0,0] if stage=='external' else [0]*7)
                out.append([k,ok,e,x,dt,outs])
            print(json.dumps([key[0],key[1],key[2],out],separators=(',',':')),file=f)


if __name__=='__main__':
    export(Path(sys.argv[1]),sys.argv[2])
