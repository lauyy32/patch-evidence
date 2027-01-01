"""A fallback-aware verifier. Only query observations which can still change a decision."""
def seek(order,fallback,run,budget=None,skip=True):
    """If a direct success is seen, use it. Otherwise keep the old winner.
    Call in fixed static order. With a limited budget, skip a last useless test of the fallback.
    """
    order=list(order)
    if len(set(order))!=len(order) or fallback not in order:raise ValueError("invalid slate")
    if budget is None:budget=len(order)
    if budget<0:raise ValueError('negative budget')
    seen=[]
    for i,k in enumerate(order):
        left=budget-len(seen)
        if not left:break
        if skip and k==fallback and (left==1 or i==len(order)-1):continue
        seen.append(k)
        if run(k):return k,seen
    return fallback,seen
