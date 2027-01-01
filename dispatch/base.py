"""Shared rank primitives. No outcomes."""
import csv,json,gzip,hashlib,sys,math,re
from pathlib import Path
from collections import Counter,defaultdict
from statistics import mean
D=Path(__file__).resolve().parent
ROOT=D.parent
def key(s):return hashlib.sha256(s.encode()).hexdigest()[:20]
def write(p,rows):
    import io
    rows=list(rows)
    b=io.StringIO()
    w=csv.DictWriter(b,fieldnames=rows[0],lineterminator='\n')
    w.writeheader();w.writerows(rows)
    dump(p,b.getvalue().encode())
def dump(p,b):
    f=D/p
    if p.endswith('.gz'):b=gzip.compress(b,mtime=0)
    if f.exists():assert f.read_bytes()==b,p
    else:f.write_bytes(b)
    print(p,len(b),hashlib.sha256(b).hexdigest(),flush=True)
def table(p):
    with (gzip.open if str(p).endswith('.gz') else open)(D/p,'rt',encoding='utf8') as f:return list(csv.DictReader(f))
def compact(p,z):dump(p,json.dumps(z,separators=(',',':')).encode())
def load(p):return json.loads(gzip.decompress((D/p).read_bytes()))
def old():
    names=set((ROOT/'witness/prior.txt').read_text().lower().splitlines())
    names.update(x['repo'].lower() for x in table(ROOT/'corroboration/ordinary_rows.csv'))
    for f in ['paid','multi','reserve','overlap']:
        names.update(x['repo'].lower() for x in json.load(gzip.open(ROOT/f'arbitration/{f}_pred.gz')).values())
    names.update(x['repo'].lower() for x in json.load(open(ROOT/'witness/cohort.json')).values())
    import lzma
    for f in (ROOT/'corroboration/family_data').glob('y*.xz'):
        names.update(x[0].lower() for x in json.loads(lzma.decompress(f.read_bytes())))
    return names|{s.split('/')[-1] for s in names}

def scores(pool):
    n=len(pool)
    sims=[[len(x&y) if i!=j else 0 for j,y in enumerate(pool)] for i,x in enumerate(pool)]
    deg=[sum(2*h/max(1,len(x)+len(y)) for h,y in zip(row,pool)) for row,x in zip(sims,pool)]
    if not sum(deg):deg=[1]*n
    ct=Counter(e for x in pool for e in x)
    wt=Counter()
    for x,g in zip(pool,deg):
        for e in x:wt[e]+=g
    mass=sum(map(len,pool));norm=sum(v*v for v in ct.values());ws=sum(deg)
    wm=sum(len(x)*g for x,g in zip(pool,deg))
    out=[]
    for i,(x,row) in enumerate(zip(pool,sims)):
        a=len(x);hit=sum(row);b=mass-a
        ao=[h/len(y)*(h/a)**.3 if h else 0. for h,y in zip(row,pool)]
        pt=[h/max(1,len(y)+.3*(a-h)) for h,y in zip(row,pool)]
        def sec(v):return sorted(v+[0,0])[-2]
        den=max(1,n-1)
        d=max(1e-10,ws-deg[i])
        prob=[max(0,(wt[e]-deg[i])/d) for e in x]
        out.append(dict(ao=sum(ao)/den,ptv=sum(pt)/den,
            j=sum(h/max(1,a+len(y)-h) for h,y in zip(row,pool))/den,
            ht=hit/max(1,b+.3*(a*den-hit)),
            omit=sum((ct[e]-1)**2 for e in x)/max(1,norm-sum(2*ct[e]-1 for e in x)),
            sct=sum(prob)/max(1e-10,(wm-a*deg[i])/d+.3*sum((1-v)**2 for v in prob)),
            spectral=sum(v*g for v,g in zip(ao,deg))/d,
            ao2=sum(ao)*sec(ao),ptv2=sum(pt)*sec(pt),mass=sum(ao),ptmass=sum(pt)))
    return out
def paired(terms):
    import numpy as np
    num,den=zip(*terms)
    a,b=np.array(num,float),np.array(den,float)
    rng=np.random.default_rng(2801)
    draws=[]
    for j in range(40):
        ii=rng.integers(len(a),size=(250,len(a)))
        draws.extend(a[ii].sum(axis=1)/b[ii].sum(axis=1))
    lo,hi=np.percentile(draws,[2.5,97.5])
    return dict(pp=round(100*a.sum()/b.sum(),4),lo=round(lo*100,4),hi=round(hi*100,4),
                loo=round(100*min((a.sum()-a)/(b.sum()-b)),4) if len(a)>1 else '')
