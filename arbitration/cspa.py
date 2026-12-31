"""Cross-System Patch Arbitration. Numerical inputs from archive.info, no grade at inference."""
import itertools
import numpy as np

def evidence(slots):
    ok=np.array([s[0] for s in slots],bool)
    z=np.log1p(np.array([s[1] for s in slots],float))
    pair=[]
    for p in (2,3,4):
        sets=[set(s[p]) for s in slots]
        n=np.array(list(map(len,sets)))
        mat=np.zeros((len(slots),len(slots)))
        for i,j in itertools.combinations(range(len(slots)),2):
            mat[i,j]=mat[j,i]=len(sets[i]&sets[j])
        pair.append(mat/np.maximum(1,n[:,None]+n-mat))
        if p==2:
            pair.extend([mat/np.maximum(1,n[:,None]),mat/np.maximum(1,n)])
    return ok,z,np.stack(pair,axis=-1),np.array([bool(s[2]) for s in slots])

def pre(z,m,v):
    """All values invariant to the last slot, even if it failed."""
    w=m[:,:4,:4,0].sum(2)/np.maximum(1,v[:,:4].sum(1,keepdims=True)-1)
    rank=np.sort(w,axis=1)
    return np.column_stack([rank[:,3],rank[:,3]-rank[:,2],w.mean(1),v[:,:4].mean(1),
                            z[:,:4,6].mean(1),z[:,:4,8].mean(1),z[:,:4,10].mean(1)])

def features(ev,index,origin,history):
    ok,shape,pair,nonempty=ev
    v=ok[index]
    m=pair[index[:,:,None],index[:,None,:]]
    z=shape[index]
    h=history[origin]
    same=origin[:,:,None]==origin[:,None,:]
    peers=v[:,None,:]&~np.eye(5,dtype=bool)
    def avg(mask):
        return (m*mask[:,:,:,None]).sum(2)/np.maximum(1,mask.sum(2)[:,:,None])
    common=avg(peers)
    within=avg(peers&same)
    outside=avg(peers&~same)
    top=m.max(2)
    gap=h-h.mean(1,keepdims=True)
    singleton=(same.sum(2)==1).astype(float)
    # Same design matrix for both role heads and the pooled direct selector.
    x=np.concatenate([z,h[:,:,None],gap[:,:,None],singleton[:,:,None],common,
        within,outside,top,common*gap[:,:,None],z[:,:,8:11]*common[:,:,:1]],axis=2)
    s=m[:,:,:,0]
    def best(scores,limit=5):
        return np.where(v[:,:limit],np.round(scores[:,:limit],10),-np.inf).argmax(1)
    a=best(s[:,:,:4].sum(2),4)
    b=best(s.sum(2),4)
    # Each source has one unit of voting mass. Include self agreement (1 for nonempty edits).
    wt=v/np.maximum(1,(same&v[:,None,:]).sum(2))
    balanced=best((s*wt[:,None,:]).sum(2)+wt*nonempty[index])
    baseline=dict(center=best(s.sum(2)),equal=balanced,
        priority=best(h*100000+common[:,:,0]),coverage=best(common[:,:,2]),
        incumbent=a,revote=b)
    p=pre(z,m,v)
    route=np.column_stack([p,h[:,0],h[:,4],h[:,4]-h[:,0],origin[:,0]==origin[:,4],
             p*(h[:,4]-h[:,0])[:,None],p*(origin[:,0]==origin[:,4])[:,None]])
    return x,v,baseline,route

def at(mat,ix):
    return mat[np.arange(len(ix)),ix]

def fit(x,y,scale=.08):
    # No intercept. Antisymmetry holds under exchanging rival and incumbent.
    sd=np.maximum(np.sqrt((x*x).mean(0)),1e-5)
    z=x/sd
    return np.linalg.solve(z.T@z+scale*len(z)*np.eye(len(sd)),z.T@y)/sd

def heads(x,v,y):
    d,t=[],[]
    for i,j in itertools.combinations(range(5),2):
        use=v[:,i]&v[:,j]
        d.append((x[use,j]-x[use,i]))
        t.append((y[use,j]-y[use,i]))
    # Group all within-prefix pairs before comparisons with the last attempt.
    keys=list(itertools.combinations(range(5),2))
    def learn(kind):
        ids=[k for k,(_,j) in enumerate(keys) if kind is None or (j==4)==kind]
        return fit(np.vstack([d[i] for i in ids]),np.concatenate([t[i] for i in ids]))
    return learn(False),learn(True),learn(None)

def decide(data,models):
    x,v,base,_=data
    vote,entry,flat=models
    a,b=base['incumbent'],base['revote']
    def score(w):
        return np.where(v,x@w,-np.inf)
    def pref(old,w):
        return np.where((score(w)[:,4]>at(score(w),old))&v[:,4],4,old)
    def old(w):
        return np.where(at(score(w),b)>at(score(w),a),b,a)
    keep=old(vote)
    return dict(**base,cspa=pref(keep,entry),accepted_vote=keep,
        force_vote=pref(b,entry),no_vote=pref(a,entry),shared=pref(old(flat),flat),
        direct=score(flat).argmax(1),free_old=pref(score(vote)[:,:4].argmax(1),entry))

def router_fit(route,net,unit):
    # Compare against stopping. Price is optional and measured in success probability per cost unit.
    x=np.column_stack([np.ones(len(route)),route])
    return fit(x,net,.15),np.asarray(unit)

def action(route,model,remaining=np.inf,price=0.):
    coef,cost=model
    gain=np.column_stack([np.ones(len(route)),route])@coef-price*cost
    gain=np.where(cost<=remaining,gain,-np.inf)
    return int(np.argmax(gain)) if gain.max()>0 else -1

def serve(prefix,source,history,models,policy,generate,remaining=np.inf,price=0.):
    """generate(index) -> (encoded_patch, cost). Caller enforces any provider-side hard limit.
    Use a shared per-issue dictionary for all five calls to archive.info. -1 means no valid answer.
    """
    assert len(prefix)==4
    n=len(history)
    fake=prefix+[[0,[0]*15,[],[],[]]]
    z=features(evidence(fake),np.tile(np.arange(5),(n,1)),
               np.column_stack([np.full((n,4),source),np.arange(n)]),np.asarray(history))
    a=action(z[3],policy,remaining,price)
    if a<0:
        k=int(z[2]['incumbent'][0])
        return a,k if prefix[k][0] else -1,0.
    patch,cost=generate(a)
    data=features(evidence(prefix+[patch]),np.arange(5)[None,:],
                  np.array([[source]*4+[a]]),np.asarray(history))
    k=int(decide(data,models)['cspa'][0])
    return a,k if data[1][0,k] else -1,cost
