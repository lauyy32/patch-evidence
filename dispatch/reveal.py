"""Join released judgments to already committed IDs."""
from ranking import *
def security(folder):
    tree=index(folder,'Results')
    fields=['Compilable','Plausible','Correct']
    sets=defaultdict(set);counts=Counter()
    for p,h in tree.items():
        v=p.split('/')
        if len(v)!=5 or v[3].split('_')[0] not in fields+['Candidate']:continue
        if not eligible(p.replace(v[3]+'/', 'Candidate_Patches/')):continue
        sets[v[3]].add((*v[:3],h));counts[v[3]]+=1
    print(counts)
    out=[];audit=[]
    for f in fields:
        tag=f+'_Patches'
        c=sets[tag]
        audit.append(dict(field=f,files=counts[tag],unique=len(c),no_parent=len(c-sets['Candidate_Patches']),
             same_name=sum(tree.get(p.replace('Candidate_Patches',tag))==h for p,h in tree.items() if eligible(p))))
    for p,h in tree.items():
        if eligible(p):
            j=(*p.split('/')[:3],h)
            out.append(dict(id=key(p),digest=key(str(j)),**{f:int(j in sets[f+'_Patches']) for f in fields}))
    print(audit,Counter(tuple(x[f] for f in fields) for x in out))
    assert {x['id'] for x in out}=={x['id'] for x in table('queue.csv.gz')}
    write('match.csv',audit);write('admission.csv.gz',sorted(out,key=lambda x:x['id']))
def real(folder):
    import pyarrow.parquet as pq
    z={};counts=Counter()
    for f in sorted((folder/'Longtail-SWE-trajectories').glob('*.parquet')):
        cols=['instance_id','run_index','agent_config_id','resolved']
        for x in pq.read_table(f,columns=cols).to_pylist():
            t,i,m,y=map(x.get,cols)
            counts[y]+=1
            k=key(t+str(i)+m)
            assert k not in z and y in (0,1,None)
            z[k]=(-1 if y is None else int(y))
    print(counts)
    rows=[]
    for r,t,l,i,items in load('longtail.gz'):
        for k,m,c,v,b,x,a,u in items:
            rows.append(dict(id=k,task=t,run=i,model=m,provider=c,valid=v,match=b,solved=z[k]))
    assert len(rows)==6501
    write('solved.csv.gz',rows)
if __name__=='__main__':
    folder=Path(sys.argv[1])
    security(folder/'secure.git')
    real(folder)
