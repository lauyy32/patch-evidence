"""Post-hoc. Three candidates of one configuration. The other configurations can vote but never win."""
from longtail import *
from report import compare
def features(task,z):
    data=[]
    names=sorted({x[1] for x in z})
    for m in names:
        own=[v for v in z if v[1]==m]
        valid=sorted([v for v in own if v[3]])
        company=own[0][2]
        first=next((v[0] for v in own if v[3]),'-')
        choices={'first':first}
        xs=[v[5] for v in valid]
        for tag,peers in [('self',[]),('all',[v for v in z if v[3] and v[1]!=m]),
                          ('outside',[v for v in z if v[3] and v[2]!=company])]:
            sets=xs+[v[5] for v in peers]
            a=scores(sets)
            # Distribution of supplier families supporting each discriminating edit.
            family=defaultdict(set)
            for v in peers:family[v[2]].update(v[5])
            c=Counter(e for s in family.values() for e in s)
            candidates=[]
            for j,v in enumerate(valid):
                x=xs[j]
                b={k:round(a[j][k],10) for k in ['ao','ptv','ht','j','sct','omit','spectral']}
                b.update(api=round(a[j]['ao']+.25*v[6][2],10),words=round(a[j]['ao']+.25*v[6][0],10),
                         quorum=sum(c[e]>=2 for e in x),family=sum(c[e] for e in x),
                         family_sq=sum(c[e]**2 for e in x),length=len(x))
                candidates.append(b)
            for k in ['ao','ptv','ht','j','sct','omit','spectral','api','words','quorum','family','family_sq','length']:
                choices[tag+'_'+k]=valid[max(range(len(xs)),key=lambda j:candidates[j][k])][0] if xs else '-'
        data.append(dict(task=task,model=m,provider=company,n=len(valid),**choices))
    return data
def project(folder):
    import pyarrow.parquet as pq
    keys={r['task']:r['repo'] for r in table('longtail_lock.csv.gz')}
    groups=defaultdict(list)
    for f in sorted((folder/'Longtail-SWE-trajectories').glob('*.parquet')):
        for v in pq.read_table(f,columns=['instance_id','run_index','agent_config_id','model_patch']).to_pylist():
            t=v['instance_id']
            if t not in keys:continue
            k=key(t+str(v['run_index'])+v['agent_config_id'])
            groups[t].append((k,v['model_patch'] or ''))
    raw={k:p for g in groups.values() for k,p in g}
    out=[];pools=defaultdict(list)
    for r,t,l,i,z in load('longtail.gz'):
        for v in z:
            v[5]=patch(raw[v[0]])[0] if v[3] else set()
            pools[t].append(v)
    for i,(t,z) in enumerate(sorted(pools.items())):
        assert len(z)==33
        out.extend(features(t,z))
    write('family_picks.csv.gz',out)
def run():
    keys={r['task']:r['repo'] for r in table('longtail_lock.csv.gz')}
    y={x['id']:int(x['solved']=='1') for x in table('solved.csv.gz')}
    groups=defaultdict(lambda:defaultdict(list))
    for x in table('family_picks.csv.gz'):
        d={m:y.get(x[m],0) for m in list(x)[4:]}
        for g in ('all',x['provider'],x['model']):groups[g][keys[x['task']]].append(d)
    write('family.csv',[compare(v,'outside_family_sq',m,group=g) for g,v in groups.items() for m in d])
if __name__=='__main__':
    if len(sys.argv)>1:project(Path(sys.argv[1]))
    run()
