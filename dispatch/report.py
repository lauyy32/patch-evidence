from base import *
def compare(groups,target,method,**kw):
    a=b=win=loss=0;terms=[]
    for g,rows in sorted(groups.items()):
        diff=0
        for x in rows:
            t=x[target];m=x[method]
            a+=t;b+=m;win+=int(t>m);loss+=int(t<m);diff+=t-m
        terms.append((diff,len(rows)))
    return dict(**kw,target=target,method=method,n=sum(x[1] for x in terms),repos=len(terms),
                passed=b,delta=a-b,gain=win,harm=loss,**paired(terms))
def real():
    ys={r['id']:int(r['solved'])==1 for r in table('solved.csv.gz')}
    rows=table('longtail_lock.csv.gz')
    out=[]
    for mode in ['all','match']:
        groups=defaultdict(list)
        for x in rows:
            if x['mode']==mode:groups[x['repo']].append({m:int(ys.get(x[m],0)) for m in list(x)[7:]})
        for m in next(iter(groups.values()))[0]:
            out.append(compare(groups,'api_ao',m,mode=mode))
    write('ordinary.csv',out)
def controlled():
    groups=defaultdict(list)
    a=b=n=c=d=e=0
    for (r,f,t,v,cards,q,choices,resp),(s,w,h,k,y) in zip(load('public.gz'),load('hidden.gz')):
        assert t==s and v==w
        a+=h;b+=k;n+=int(k>0)
        c+=len(cards)*len(cards[0]);d+=q*len(cards);e+=h*(len(cards)+1)
        groups[r].append({m:int(y[j]==1) for m,j in choices.items()})
    print('retained, proposed, valid, public tests, neighbors, heldout',n,a,b,c,d,e)
    write('behavior.csv',[compare(groups,'boundary',m) for m in choices])
def safety():
    y={r['id']:r for r in table('admission.csv.gz')}
    z=table('queue.csv.gz')
    assert len(y)==len(z)==len(set(r['id'] for r in z))
    out=[];detail=[]
    for cohort in ['compiled','all','unique']:
        groups=defaultdict(list);seen=set()
        for x in sorted(z,key=lambda a:a['id']):
            u=y[x['id']]
            if cohort!='all' and not int(u['Compilable']):continue
            if cohort=='unique' and u['digest'] in seen:continue
            seen.add(u['digest'])
            groups[x['project']].append(x)
        for endpoint in ['Plausible','Correct']:
            for budget in [20,10,30]:
                if endpoint=='Correct' and budget!=20:continue
                def passed(x):return int(y[x['id']][endpoint])
                cases=[]
                for g,rows in sorted(groups.items()):
                    k=len(rows)*budget//100
                    n=len(rows)-k;bad=sum(1-passed(r) for r in rows)
                    vals={};expected={}
                    for m in list(z[0])[4:]:
                        s=sorted(rows,key=lambda x:(float(x[m]),x['id']))
                        vals[m]=bad-k+sum(map(passed,s[:k]))
                        cut=float(s[k][m])
                        lower=[x for x in s if float(x[m])<cut]
                        equal=[x for x in s if float(x[m])==cut]
                        expected[m]=bad-k+sum(map(passed,lower))+(k-len(lower))*mean(map(passed,equal))
                    if cohort=='compiled' and endpoint=='Plausible' and budget==20:
                        detail.append(dict(project=g,total=len(rows),admit=n,bad=bad,**vals))
                    cases.append((n,bad,vals,expected))
                for m in vals:
                    terms=[(v[m]-v['ao2'],n) for n,bad,v,e in cases]
                    out.append(dict(cohort=cohort,endpoint=endpoint,budget=budget,method=m,
                        repos=len(cases),approved=sum(n for n,bad,v,e in cases),wrong=sum(v[m] for n,bad,v,e in cases),
                        tie_expected=round(sum(e[m] for n,bad,v,e in cases),4),saved=sum(a for a,b in terms),
                        better=sum(a>0 for a,b in terms),worse=sum(a<0 for a,b in terms),**paired(terms)))
    write('safety.csv',out);write('projects.csv',detail)
if __name__=='__main__':
    real();safety()
    if (D/'hidden.gz').exists():controlled()
