"""Fixed assignment. No repair assertions or success labels are read here."""
import csv,json,gzip,hashlib,math
from pathlib import Path
from collections import Counter
D=Path(__file__).resolve().parent

def scores(pool):
    # Independent pairwise implementation, with leave-one-out reference masses.
    atoms={i:set(row[2]) for i,row in enumerate(pool) if row[1]}
    out={}
    for i,x in atoms.items():
        other=[y for j,y in atoms.items() if i!=j]
        c=Counter(a for y in other for a in y)
        common=[len(x&y) for y in other]
        mass=sum(map(len,other))
        hit=sum(common)
        size=len(x)*len(other)
        norm=sum(w*w for w in c.values())
        def tv(a):return hit/max(1,mass+a*(size-hit))
        out[i]=dict(ht=tv(.3),omit=sum(c[a]**2 for a in x)/max(1,norm),
            cover=tv(0),microJ=tv(1),cos=hit/max(1,math.sqrt(mass*size)),
            first=0,j=sum(h/max(1,len(x|y)) for h,y in zip(common,other))/max(1,len(other)),
            ptv=sum(h/max(1,len(y)+.3*(len(x)-h)) for h,y in zip(common,other))/max(1,len(other)))
    return out

def choose(order,check):
    """Highest test tier, stable ties. The callback consumes one query."""
    if not order:return -1,[]
    best=order[0]
    level=-2
    calls=[]
    for i in order:
        tier=check(i)
        calls.append(i)
        if tier>level:best,level=i,tier
        if tier==1:break
    return best,calls

def methods(pool):
    values=scores(pool)
    for kind in ['ht','omit','cover','microJ','cos','first','j','ptv']:
        order=sorted(values,key=lambda i:-round(values[i][kind],12))
        yield 'static_'+kind,order[0] if order else -1,[]
        for label,col in [('old',4),('clean',5)]:
            pick,calls=choose(order,lambda i:pool[i][col])
            assert pick==max(order,key=lambda i:pool[i][col],default=-1)
            yield label+'_'+kind,pick,calls

def slates(z):
    a=[i for i,x in enumerate(z) if x[0]]
    b=[i for i,x in enumerate(z) if not x[0]]
    return dict(mix=a+b,strong=a,four=a[:4],balanced=a[:4]+b[:4])

def fresh():
    return list(map(json.loads,gzip.open(D/'fresh.gz')))

def predictions():
    for r,t,z in fresh():
        row=dict(repo=r,task=t)
        for name,ids in slates(z).items():
            for key,pick,calls in methods([z[i] for i in ids]):
                row[name+'_'+key]=str(ids[pick] if pick>=0 else -1)+'/'+'.'.join(str(ids[i]) for i in calls)
        yield row

def lock():
    file=D/'predictions.csv'
    rows=list(predictions())
    with file.open('w',newline='',encoding='utf8') as f:
        w=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
    digest=hashlib.sha256(file.read_bytes()).hexdigest()
    print(len(rows),digest)
    pin=D/'lock.txt'
    if pin.exists():assert pin.read_text().strip()==digest
    else:pin.write_bytes((digest+'\n').encode())

if __name__=='__main__':lock()
