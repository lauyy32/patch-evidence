"""Post-reveal length sensitivity, pooled intersection baselines, and cross-project routing."""
from base import *
def run():
    y={x['id']:int(x['Plausible']) for x in table('admission.csv.gz') if int(x['Compilable'])}
    old={x['id']:x for x in table('screen_lock.csv.gz')}
    projects=defaultdict(list);out=[];ct=defaultdict(Counter)
    for r,t,k,m,x in load('incidence.gz'):ct[r,t].update(x)
    for r,t,k,m,x in load('incidence.gz'):
        if k not in y:continue
        n=len(x);h=[ct[r,t][v]-1 for v in x]
        a=dict(length=n,intersection=sum(h),repeat=sum(v>0 for v in h),squared=sum(v*v for v in h),
               independent=sum(v>=2 for v in h))
        for m in ['mass','ao2','ptmass','ptv2','eligible_mass']:
            for p in [0,.5,1]:
                a[m+'_'+str(p)]=round(float(old[k][m])*n**p,9)
        projects[r].append((k,a))
    for b in (10,20,30):
        groups={}
        methods=list(a)
        for r,z in sorted(projects.items()):
            q=len(z)*b//100
            def wrong(m):
                order=sorted(z,key=lambda x:(x[1][m],x[0]))
                return sum(1-y[k] for k,_ in order[q:])
            groups[r]=(len(z)-q,{m:wrong(m) for m in methods})
        for r,(n,v) in groups.items():
            chosen=min(methods,key=lambda m:sum(x[m] for g,(j,x) in groups.items() if g!=r))
            v['heldout']=v[chosen]
        for m in v:
            terms=[(a[m]-a['mass_1'],n) for n,a in groups.values()]
            out.append(dict(budget=b,method=m,wrong=sum(v[m] for n,v in groups.values()),
                            gain=sum(x for x,n in terms),wins=sum(x>0 for x,n in terms),
                            losses=sum(x<0 for x,n in terms),**paired(terms)))
    write('extent.csv',out)
if __name__=='__main__':run()
