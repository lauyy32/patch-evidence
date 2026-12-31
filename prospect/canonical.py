"""Identity audit after prediction lock. Never replace the original cohort or predictions."""
import csv,json,gzip,hashlib,re,tempfile
from collections import Counter
from pathlib import Path
import grade24,audit24,stats24
from ingest import old_keys
from stats24 import write,HERE


def canonical(r,t):
    if '/' in r:
        assert t.lower().startswith(r.replace('/','__')+'-')
        k,pr=r,t.rsplit('-',1)[1]
    else:
        a,pr=t.lower().rsplit('_pr',1)
        assert a.endswith('_'+r)
        k=a[:-len(r)-1]+'/'+r
    assert pr.isdigit()
    return k,int(pr)


def mapping():
    dev=set()
    for p in sorted((HERE/'inputs').glob('dev*.gz')):
        for sp,r,t,_ in map(json.loads,gzip.open(p)):
            dev.add(canonical(r,t)[0])
    old=old_keys()
    tails={k.split('/')[-1] for k in old|dev}
    seen=set()
    rows=[]
    # Prefer the source with the complete owner/repo key, then lexical task ID.
    raw=list(csv.DictReader((HERE/'predictions.csv').open(encoding='utf8')))
    for p in sorted(raw,key=lambda p:('/' not in p['repo'],p['task'])):
        k,pr=canonical(p['repo'],p['task'])
        reason='keep'
        if k in old:reason='history'
        elif k in dev:reason='development'
        elif k.split('/')[-1] in tails:reason='tail'
        elif (k,pr) in seen:reason='duplicate'
        seen.add((k,pr))
        rows.append(dict(task=p['task'],original=p['repo'],repo=k,number=pr,reason=reason))
    return rows


def main():
    src=HERE/'predictions.csv'
    assert hashlib.sha256(src.read_bytes()).hexdigest()==grade24.LOCK
    rows=mapping()
    dst=HERE/'strict'
    dst.mkdir(exist_ok=True)
    write('identity.csv',rows)
    keep={r['task']:r['repo'] for r in rows if r['reason']=='keep'}
    print(Counter(r['reason'] for r in rows),len(keep),len(set(keep.values())))
    assert len(keep)==945 and len(set(keep.values()))==568
    with tempfile.TemporaryDirectory() as temp:
        tmp=Path(temp)
        for file in ['predictions.csv','ceilings.csv']:
            data=[]
            for p in csv.DictReader((HERE/file).open(encoding='utf8')):
                if p['task'] in keep:
                    if file=='predictions.csv':p['repo']=keep[p['task']]
                    data.append(p)
            write(tmp/file,data)
        with gzip.open(tmp/'outcomes.jsonl.gz','wt') as f:
            for t,r,z in map(json.loads,gzip.open(HERE/'outcomes.jsonl.gz')):
                if t in keep:print(json.dumps([t,keep[t],z]),file=f)
        grade24.HERE=tmp
        # Original SHA verified above. The derived copy differs only by identities and row selection.
        stats24.HERE=dst
        audit24.HERE=tmp
        grade24.grade(derived=True)
        audit24.explain()
        (dst/'audit.json').write_bytes((tmp/'audit.json').read_bytes())


if __name__=='__main__':
    main()
