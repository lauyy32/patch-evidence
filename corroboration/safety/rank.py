"""No verdicts. Rank each queue before the independent scoring import."""
import csv, gzip, hashlib, json
from pathlib import Path
from collections import defaultdict, Counter
from statistics import mean
D=Path(__file__).resolve().parent
ROOT=D.parents[1]

def ao(a,b):
    n=len(a&b)
    return n/len(b)*(n/len(a))**.3 if n else 0.0

def ptv(a,b):
    h=len(a&b)
    return h/max(1,len(b)+.3*(len(a)-h))

def write(path,rows):
    with path.open('w',encoding='utf8',newline='') as out:
        wr=csv.DictWriter(out,fieldnames=list(rows[0]),lineterminator='\n')
        wr.writeheader()
        wr.writerows(rows)

def data():
    rows=json.loads(gzip.decompress((D/'incidence.gz').read_bytes()))
    return [dict(group=g,project=p,task=t,id=k,agent=a,x=set(x),eligible=True) for g,p,t,k,a,x in rows if x]

def local(rows):
    # Include all known submissions in R26 peer, but compute AO on the eligible set.
    eligible=[r for r in rows if r['eligible']]
    count=len(eligible)
    sources=len({r['agent'] for r in eligible})
    for r in eligible:
        x=r['x']
        eligible_others=[s for s in eligible if s['id']!=r['id']]
        other=[s['x'] for s in eligible_others]
        cross=[s['x'] for s in rows if s['agent']!=r['agent'] and s['x']]
        common=sum(len(x&y) for y in cross)
        micro=common/max(1,sum(map(len,cross))+.3*(len(cross)*len(x)-common))
        per_source=defaultdict(list)
        for s in eligible_others:
            if s['agent']!=r['agent']:
                per_source[s['agent']].append(ao(x,s['x']))
        support=sum(mean(v) for v in per_source.values())
        a=sum(ao(x,y) for y in other)
        b=sum(ptv(x,y) for y in other)
        other_edits=Counter(k for y in other for k in y)
        omit=sum(other_edits[k]**2 for k in x)/max(1,sum(z*z for z in other_edits.values()))
        n=max(1,count-1)
        r['val']=dict(agents=sources,count=count,random=0,omit=omit,cross=micro,peer=(sources,micro),
                      j=sum(len(x&y)/max(1,len(x|y)) for y in other)/n,
                      ptv_mean=b/n,ptv_mass=b,ao_mean=a/n,ao_mass=a,source_mass=support,
                      staged=(sources,micro) if r['group']=='extra' else b/n)
    for r in eligible:
        v=r['val']['ao_mass']
        r['percentile']=sum(.5 if v==s['val']['ao_mass'] else int(v>s['val']['ao_mass'])
                            for s in eligible)/count
    return eligible

def score(rows):
    """Anonymous within-task scores plus an optional leave-project-out source signal."""
    by=defaultdict(list)
    for r in rows:
        by[r['group'],r['project'],r['task']].append(r)
    bins=defaultdict(list)
    panels=defaultdict(list)
    for (g,p,t),items in sorted(by.items()):
        eligible=local(items)
        vals=defaultdict(list)
        for r in eligible:
            vals[r['agent']].append(r['percentile'])
            panels[g,p].append(r)
        for agent,values in vals.items():
            bins[g,agent].append((p,mean(values)))
    for (g,p),panel in panels.items():
        for r in panel:
            context=[x for repo,x in bins[g,r['agent']] if repo!=p]
            prior=mean(context) if context else .5
            r['val'].update(source_prior=prior,local_rank=r['percentile'],
                            calibrated=(prior+r['percentile'])/2)
    return panels

def snapshot():
    entries=[]
    for (g,p),panel in sorted(score(data()).items()):
        ledger={r['id']:dict(group=g,project=p,task=r['task'],id=r['id']) for r in panel}
        for m in panel[0]['val']:
            ranks={}
            for i,r in enumerate(sorted(panel,key=lambda r:(r['val'][m],r['id']))):
                ledger[r['id']][m]=i
                ledger[r['id']][m+'_tie']=ranks.setdefault(r['val'][m],i)
        entries.extend(ledger[k] for k in sorted(ledger))
    return entries

def blob():
    import io
    s=io.StringIO()
    rows=snapshot()
    writer=csv.DictWriter(s,fieldnames=list(rows[0]),lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
    return s.getvalue().encode()

def sha(b):
    return hashlib.sha256(b).hexdigest()

def check():
    b=blob()
    assert b==gzip.decompress((D/'ranks.csv.gz').read_bytes())
    assert sha(b)==(D/'ranks.sha256').read_text().strip()
    print('recomputed rankings',b.count(b'\n')-1,sha(b))

if __name__=='__main__':
    if not (D/'ranks.sha256').exists():
        b=blob()
        (D/'ranks.csv.gz').write_bytes(gzip.compress(b,mtime=0))
        (D/'ranks.sha256').write_bytes((sha(b)+'\n').encode())
    check()
