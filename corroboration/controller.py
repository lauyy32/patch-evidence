"""R27, purely offline. select() uses ordinary task-local evidence.
review() returns a set of IDs for human review in ONE project, never a deployment.
"""
from collections import defaultdict
from math import floor
if __package__:
    from .certificate import ao_kernel,select_with_exact_reference_stop
else:
    from certificate import ao_kernel,select_with_exact_reference_stop

def select(candidates,check=None):
    """Ordinary stable mean AO; regression test tier +1 > 0 > -1."""
    xs={i:frozenset(x) for i,x in enumerate(candidates) if x is not None}
    values={i:sum(ao_kernel(x,y) for j,y in xs.items() if j!=i)/max(len(xs)-1,1) for i,x in xs.items()}
    order=sorted(xs,key=lambda i:-round(values[i],12))
    if not order or check is None:return (order or [-1])[0],[]
    seen={}
    for i in order:
        seen[i]=check(i)
        if seen[i] not in (-1,0,1):raise ValueError('test tier must be -1, 0 or 1')
        if seen[i]==1:break
    return max(seen,key=seen.get),list(seen)

def mass(values,second=False):
    total=sum(values)
    if not second:return total
    a=b=0.
    for x in values:
        if x>=a:b,a=a,x
        elif x>b:b=x
    return total*b

def review(rows,pct=20,*,second=False,mode='size'):
    """rows = (task, unique_id, edit_set) for eligible submissions only.
    mode: full, unit (unobserved votes up to 1), size (cardinality bound).
    Ties use id. Return review set, number of intersections read, total pairs.
    """
    if mode not in ('size','unit','full') or not 0<=pct<=100:raise ValueError('bad setting')
    items=list(rows)
    ids=[k for t,k,a in items]
    if len(set(ids))!=len(ids):raise ValueError('duplicate id')
    pool=[frozenset(a) for t,k,a in items]
    groups=defaultdict(list)
    for i,(t,k,a) in enumerate(items):groups[t].append(i)
    peers={i:[j for j in z if j!=i] for z in groups.values() for i in z}
    k=floor(len(items)*pct/100)
    possible=sum(map(len,peers.values()))//2
    def value(i,j,h):
        return h/len(pool[j])*(h/len(pool[i]))**.3 if h else 0.
    lo=[dict.fromkeys(js,0.) for js in peers_order(peers)]
    hi=[{j:1. if mode=='unit' else value(i,j,min(len(pool[i]),len(pool[j]))) for j in js}
        for i,js in enumerate(peers_order(peers))]
    lower=[0.]*len(ids)
    upper=[mass(list(row.values()),second) for row in hi]
    seen=set()
    def reveal(i):
        if i in seen:raise RuntimeError("expected unresolved row")
        for j in peers[i]:
            if j in seen:continue
            h=len(pool[i]&pool[j])
            lo[i][j]=hi[i][j]=value(i,j,h)
            lo[j][i]=hi[j][i]=value(j,i,h)
            lower[j]=mass(list(lo[j].values()),second)
            upper[j]=mass(list(hi[j].values()),second)
        seen.add(i)
        lower[i]=upper[i]=mass(list(lo[i].values()),second)
    if mode=='full':
        for i in range(len(ids)):reveal(i)
    while True:
        # Every outsider has score at least the minimum outsider lower endpoint.
        order=sorted(range(len(ids)),key=lambda i:(upper[i],ids[i]))
        if k in (0,len(ids)):break
        a=order[k-1]
        b=min(order[k:],key=lambda i:(lower[i],ids[i]))
        if (upper[a],ids[a]) < (lower[b],ids[b]):break
        reveal(max((b,a),key=lambda i:upper[i]-lower[i]))
    needed=possible-sum(sum(j not in seen for j in peers[i]) for i in peers if i not in seen)//2
    return {ids[i] for i in order[:k]},needed,possible

def peers_order(peers):
    return [peers[i] for i in range(len(peers))]
