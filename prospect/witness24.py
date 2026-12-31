"""Allocate a probe only to an alternative that can still become the answer."""
from policy import slate, STRONG, OTHER, MIX


def state(pair):
    q,p=pair
    # No negative execution evidence gets treated as a success.
    return -1 if min(q,p)<0 else 2*q+p


def stop(order,ask,limit,optimistic=3):
    # Each remaining contender could pass both checks. At equal state, order is fixed.
    got={}
    for i in order[:limit]:
        got[i]=state(ask(i))
        if got[i]==optimistic:
            break
    return max(order,key=lambda i:got.get(i,0),default=-1),list(got)


def choices(z,idx,cap=8):
    _,s=slate(z,idx)
    budget=cap-len(idx)
    out={}
    for kind in ['omit','ht','cover','j']:
        order=sorted(s,key=lambda i:round(s[i][kind],12),reverse=True)
        consult=lambda i:z[i][-1][:2]
        w,c=stop(order,consult,budget)
        out['tier_'+kind]=(w,idx,c)
        if budget>=len(idx):
            top=max(order,key=lambda i:state(consult(i)),default=-1)
            assert w==top
            out['all_'+kind]=(w,idx,order)
    if budget>=len(idx):
        top=max((state(z[i][-1][:2]) for i in s),default=-1)
        eligible=[i for i in s if state(z[i][-1][:2])==top]
        out['pass_first']=(next(iter(eligible),-1),idx,list(s))
        for kind in ['ht','omit','cover']:
            votes=slate(z,eligible)[1]
            # Eliminate failed or less informative peers before pooling their edits.
            w=max(eligible,key=lambda i:(round(votes[i][kind],12),round(s[i][kind],12)),default=-1)
            out['filtered_'+kind]=(w,idx,list(s))
        # Per-atom contrast: how often the same edit is supported on both sides.
        good=eligible
        bad=[i for i in s if state(z[i][-1][:2])<0]
        def contrast(i):
            a=z[i][2]
            def sim(j):
                return len(a&z[j][2])/max(1,len(a|z[j][2]))
            pos=sum(sim(j) for j in good if j!=i)/max(1,len(good)-1)
            neg=sum(sim(j) for j in bad)/max(1,len(bad))
            return round(pos-neg,12),round(s[i]['ht'],12)
        out['contrast']=(max(eligible,key=contrast,default=-1),idx,list(s))
    return out


def extra(z):
    out={}
    for name,idx in [('strong4',STRONG[:4]),('other4',OTHER[:4]),('mixed4',STRONG[:2]+OTHER[:2]),
                     ('strong6',STRONG[:6]),('mixed6',STRONG[:3]+OTHER[:3])]:
        for k,v in choices(z,idx).items():
            out[name+'_'+k]=v
    return out
