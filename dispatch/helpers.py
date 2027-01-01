"""Check the two reviewer diagnostics against the prior ordinary panels."""
from base import *
def project(folder):
    sys.path.insert(0,str(ROOT/'corroboration'))
    import common,pools
    # Exclude the present folder's similarly named script.
    import importlib.util
    s=importlib.util.spec_from_file_location('prior_family',ROOT/'corroboration/family.py')
    mod=importlib.util.module_from_spec(s);s.loader.exec_module(mod)
    labs={(t,m,i):int(y) for r,t,z in common.read(folder/'y_test.gz') for m,i,y in z}
    first=[];rows=[];sizes=defaultdict(list)
    for r,t,gs in mod.blocks(folder,'test'):
        for m,z in gs.items():
            for i,c,model,h,a in z:sizes['panel',labs[t,m,i]].append(len(a))
            if len({v[3] for v in z})<2 or z[0][1] not in ('anthropic','openai'):continue
            first.append(labs[t,m,z[0][0]])
            pool={i:a for i,c,model,h,a in z}
            own=common.scores(pool);picks=dict(own=common.pick(own,'ao'))
            for k,bank in [('open',{'alibaba','deepseek','minimax','zhipu','xiaomi'}),('external',set(v[0][1] for v in gs.values())-{z[0][1]})]:
                choices=[v[0][4] for v in gs.values() if v[0][1] in bank]
                votes={i:common.metrics(a,choices) for i,a in pool.items()}
                for q in ['ao','ht','omit','ptv']:picks[k+'_'+q]=common.pick(votes,q)
            rows.append(dict(repo=r,task=t,config=m,**{k:labs[t,m,i] for k,i in picks.items()}))
    for s,r,t,p in pools.pools():
        for strong,valid,x,reg,y,f in p:
            if valid:sizes['Qwen',int(y)].append(len(x))
            if valid and s=='24':sizes['R24',int(y)].append(len(x))
    write('helper_rows.csv.gz',rows)
    compact('first.gz',first)
    write('sizes_by_split.csv',[dict(group=g,failed=len(sizes[g,0]),passed=len(sizes[g,1]),
         fail_mean=round(mean(sizes[g,0]),4),pass_mean=round(mean(sizes[g,1]),4),
         ratio=round(mean(sizes[g,0])/mean(sizes[g,1]),4)) for g in ('panel','Qwen','R24')])
def summarize():
    rows=table('helper_rows.csv.gz')
    for r,y in zip(rows,load('first.gz')):r['first']=y
    result=[]
    for m in list(rows[0])[3:]:
        by=defaultdict(list)
        for x in rows:by[x['task']].append(int(x[m]))
        result.append(dict(method=m,n=len(rows),passed=sum(map(sum,by.values())),tasks=len(by),
                           macro=round(100*mean(mean(v) for v in by.values()),4)))
    write('helpers.csv',result[:-1])
    write('first.csv',result[-1:])
if __name__=='__main__':
    if len(sys.argv)>1:project(Path(sys.argv[1]))
    summarize()
