"""Worst surviving coverage after withdrawal of one witness. Archived numeric sets only."""
from base import *
def residual(x,others):
    owners={}
    for k,z in others:
        for a in x&z:
            if a not in owners:owners[a]=k
            elif owners[a]!=k:owners[a]=None
    private=Counter(v for v in owners.values() if v is not None)
    return len(owners),len(owners)-sum(private.values()),len(owners)-max(private.values(),default=0)
def cohorts():
    u={x['id']:x for x in table('admission.csv.gz')}
    for r,t,k,m,x in load('incidence.gz'):
        v=u[k]
        yield 'SoK',r,t,k,m,set(x),int(v['Plausible']) if int(v['Compilable']) else None
    d=ROOT/'corroboration/safety'
    lab={x['id']:int(x['verdict']=='pass') for x in table(d/'labels.csv')}
    for g,r,t,k,m,x in load(d/'incidence.gz'):
        if x:yield g,r,t,k,m,set(x),lab[k]
    sup=json.loads((ROOT/'recheck/support.json').read_bytes())
    for x in table(ROOT/'prospect/security.csv'):
        if sum(int(x['v'+str(j)]) for j in [1,2,3])==3:
            yield 'extra',x['project'],x['task'],x['id'],x['agent'],set(sup[x['id']][2]),int(x['post'])
    lab={x['id']:int(x['post']) for x in table(ROOT/'transfer/post.csv')}
    for r,t,k,m,_,_,x in json.loads((ROOT/'transfer/inputs.json').read_bytes()):
        yield 'basic',r,t,k,m,set(x),lab[k]
def run():
    groups=defaultdict(list);panels=defaultdict(lambda:defaultdict(list))
    out=[]
    for g,r,t,*v in cohorts():groups[g,r,t].append(v)
    for (g,r,t),rows in sorted(groups.items()):
        a=scores([x for k,m,x,y in rows])
        for j,(k,m,x,y) in enumerate(rows):
            if y is None:continue
            shared,twice,safe=residual(x,[(h,z) for h,b,z,w in rows if h!=k])
            _,_,tool=residual(x,[(b,z) for h,b,z,w in rows if h!=k])
            _,_,unique=residual(x,[(frozenset(z),z) for h,b,z,w in rows if h!=k and z!=x])
            v={b:round(a[j][b],12) for b in ('mass','ptmass','ao2','ptv2')}
            v.update(shared=shared,twice=twice,residual=safe,tool=tool,distinct=unique)
            panels[g][r].append((k,1-y,v))
    for g,p in panels.items():
        for b in (10,20,30):
            result=[]
            for r,z in sorted(p.items()):
                n=len(z)*b//100;fixed={};exp={}
                for m in v:
                    order=sorted(z,key=lambda x:(x[2][m],x[0]))
                    cut=order[n][2][m]
                    keep=[w for k,w,a in z if a[m]>cut]
                    tied=[w for k,w,a in z if a[m]==cut]
                    fixed[m]=sum(w for k,w,a in order[n:])
                    exp[m]=sum(keep)+(len(z)-n-len(keep))*mean(tied)
                result.append((len(z)-n,fixed,exp))
            for m in v:
                terms=[(f[m]-f['twice'],n) for n,f,e in result]
                out.append(dict(group=g,budget=b,method=m,approved=sum(n for n,f,e in result),
                      wrong=sum(f[m] for n,f,e in result),expected=round(sum(e[m] for n,f,e in result),4),
                      gain=sum(x for x,n in terms),wins=sum(x>0 for x,n in terms),losses=sum(x<0 for x,n in terms),
                      **paired(terms)))
    write('withdraw.csv',out)
if __name__=='__main__':run()
