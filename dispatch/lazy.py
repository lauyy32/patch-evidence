"""Short-circuit the winner of total passed examples, preserving the original tie order."""
from base import *
def select(n,q,check,policy='history'):
    if n<1 or q<1:raise ValueError
    rank=0;best=q+1;fails=[0]*q;queries=[]
    for i in range(n):
        if best==0:break
        errors=0
        tests=list(range(q))
        if policy=='history':tests.sort(key=lambda j:-fails[j])
        for j in tests:
            ans=check(i,j)
            if ans not in (0,1):raise ValueError
            queries.append((i,j))
            errors+=1-ans;fails[j]+=1-ans
            if errors>=best:break
        if errors<best:best=errors;rank=i
    return rank,queries
def run():
    rows=[]
    for r,f,t,v,cards,q,choices,resp in load('public.gz'):
        n=len(cards);m=len(cards[0]);d={}
        for p in ('sequence','history'):
            w,trace=select(n,m,lambda i,j:cards[i][j],p)
            assert w==choices['count']
            d[p]=len(trace)
        # On the all-pass subset, every predecessor needs a failure and
        # the winning row must be complete to certify an all-pass result.
        rows.append(dict(repo=r,task=t,full=n*m,**d,all_pass_certificate=m+w))
    write('queries.csv',rows)
    print({k:sum(x[k] for x in rows) for k in list(rows[0])[2:]})
if __name__=='__main__':run()
