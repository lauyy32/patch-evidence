"""Behavior-first ranking of one fixed ordinary pool. No labels or model IDs."""
def pooled_score(x,bank):
    hit=total=0
    for y in bank:
        hit+=len(x.intersection(y))
        total+=len(y)
    return hit/max(1,total+.3*(len(x)*len(bank)-hit))

def choose(edits,refs,cases,base='',direct=None,*,mode='priority'):
    """Use all positions, stable ties. Each signature is a P/F/? string.
    Supply the first submission per other configuration in refs.
    Direct cards are only supplied when the panel-level trigger fired.
    """
    if not edits or len(cases)!=len(edits):raise ValueError('invalid pool')
    if mode not in ('priority','flat','lex','sources','no_ref','no_direct','no_cases','static'):
        raise ValueError('unknown decision rule')
    if direct is None:direct=['']*len(edits)
    if len(direct)!=len(edits) or len({len(s) for s in cases})!=1 or any(len(s)!=len(base) for s in direct):
        raise ValueError('misaligned cases')
    if any(set(s)-set('PF?') for s in [*cases,*direct,base]):raise ValueError('invalid observation')
    eligible=['F' in base and '?' not in base and set(s)=={'P'} for s in direct]
    def rank(i):
        x=edits[i]
        local=pooled_score(x,edits[:i]+edits[i+1:])
        cross=0 if mode=='no_ref' else pooled_score(x,refs)
        value=round(local+cross,12)
        p=cases[i].count('P')
        if mode=='static':return value
        if mode=='no_direct':return p,value
        if mode=='flat':return p+direct[i].count('P'),value
        if mode=='lex':return eligible[i],p,value
        if mode=='sources':return int(eligible[i])+int(set(cases[i])=={'P'}),value
        if any(eligible) or mode=='no_cases':return eligible[i],value
        return p,value
    return max(range(len(edits)),key=rank)
