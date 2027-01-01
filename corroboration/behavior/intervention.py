"""Post-hoc multi-layer witnesses and cost-matched decision baselines."""
from replay import (D,live,Counter,defaultdict,build,choose,cohort,pools,score,
                    overlap,features,tier,table,json,summarize)
from interfaces import ALL,selected

def add_controls(data,all_sources=False):
    rows=json.loads((D/'diagnostic.json').read_bytes())+json.loads((D/'interfaces.json').read_bytes())
    tests={r['task']:r for r in rows}
    assert len(rows)==6 and set(selected())==set(ALL)==set(tests)
    for t,r in tests.items():
        assert live.digest(ALL[t])==r['hash'] and (r['n'],r['new'])==(4,0)
        assert {'base'}|{q['h'] for qs in pools[t]['target'].values() for q in qs}==set(r['observations'])
        assert all(len(v)==4 and set(v)<=set('PF?') for v in r['observations'].values())
    def add(row):
        t,m,qs,g=row
        o=tests.get(t,{}).get('observations',{})
        direct=[o.get(k,'') for k in ['base']+[q['h'] for q in qs]]
        return t,m,qs,(g if all_sources else g[:1])+[direct]
    return {k:[add(r) for r in data[k]] for k in ['single','multi']}

def channel(row):
    """Interface first, preserving the static tie order within the winning tier."""
    t,m,qs,g=row
    I=range(len(qs))
    scores=overlap([set(features[t][q['h']]) for q in qs])
    out={}
    trusted=bool('F' in g[-1][0] and '?' not in g[-1][0])
    for name,sc in scores.items():
        def select(key):
            return max(I,key=lambda i:(key(i),sc[i]))
        def state(i,k):
            return tier(g[k][i+1])
        def signatures(i):
            return ''.join(group[i+1] for group in g)
        eligible=[state(i,-1)==2 for i in I] if trusted else []
        out['static_'+name]=max(I,key=sc.__getitem__)
        out['old_'+name]=select(lambda i:state(i,0))
        out['naive_'+name]=select(lambda i:tier(signatures(i)))
        out['pass_'+name]=select(lambda i:signatures(i).count('P'))
        out['sources_'+name]=select(lambda i:sum(tier(s[i+1])==2 for s in g))
        out['direct_'+name]=select(lambda i:state(i,-1) if trusted else state(i,0))
        out['gate_'+name]=select(lambda i:eligible[i] if any(eligible) else state(i,0))
        out['gate_old_'+name]=select(lambda i:(eligible[i] if any(eligible) else 0,state(i,0)))
        out['gate_all_'+name]=select(lambda i:(eligible[i] if any(eligible) else 0,tier(signatures(i))))
    return out

def main():
    data=add_controls(build())
    result=score(data,channel)
    records=[];swaps=[];cases=[];models=[];transfer=[];exclusions=[]
    index={t:{q['h'] for q in qs} for t,qs in live.panels()}
    for panel,rows in result.items():
        for name in rows[0][3]:
            total=sum(y[d[name]] for t,m,qs,d,y in rows)
            records.append([panel,name,total,len(rows)])
        for subset,keep in {
            'old_disagreements':lambda t,qs:t in ALL,
            'without_2_initial_cases':lambda t,qs:t not in {
                'raullenchai__rapid-mlx-227','sqlfluff__sqlfluff-7615'},
            'without_rapid_mlx':lambda t,qs:cohort[t]['repo']!='raullenchai/Rapid-MLX',
            'no_multi_digests':lambda t,qs:all(q['h'] not in index[t] for q in qs)
        }.items():
            sub=[r for r in rows if keep(r[0],r[2])]
            if sub:exclusions.append([panel,subset,len(sub),*[
                sum(y[d[k]] for t,m,qs,d,y in sub) for k in ('old_ao','gate_ao')]])
        for row,(_,_,_,d,y) in zip(data[panel],rows):
            t,m,qs,g=row
            for reference in ['static_ao','old_ao','naive_ao']:
                a,b=d[reference],d['gate_ao']
                if a!=b:
                    swaps.append([panel,reference,t,m,a,b,int(y[a]),int(y[b])])
                    if reference=='old_ao' and panel=='single':
                        transfer.append([t,m,int(y[a]),int(y[b]),int(qs[a]['h'] in index[t]),
                            int(qs[b]['h'] in index[t]),sum(q['h'] in index[t] for q in qs)])
        for m in sorted(set(r[1] for r in rows)):
            group=[row for row in rows if row[1]==m]
            models.append([panel,m,len(group),*[sum(y[d[name]] for t,_,qs,d,y in group) for name in
                    ['static_ao','old_ao','naive_ao','gate_ao','gate_ptv']]])
    labels=live.read('labels')
    for t in selected():
        d=next(r[3] for r in data['multi'] if r[0]==t)[-1]
        partial={q['h']:(s,labels[q['t']]) for task,m,qs,g in data['single'] if task==t
                 for q,s in zip(qs,g[-1][1:])}
        assert all(len({labels[q['t']] for v in pools[t]['target'].values() for q in v if q['h']==h})==1 for h in partial)
        counts=Counter((s=='PPPP',bool(ok)) for s,ok in partial.values())
        cases.append([t,d[0],len(partial),*[counts[i,j] for i in [True,False] for j in [True,False]]])
    table('interface_counts.csv',['task','base','hashes','tp','fp','fn','tn'],cases)
    table('interface_summary.csv',['panel','method','correct','n'],records)
    table('interface_swaps.csv',['panel','reference','task','model','before','after','old_correct','new_correct'],swaps)
    table('interface_overlap.csv',['task','model','old_correct','new_correct','old_in_multi','new_in_multi','pool_overlap'],transfer)
    table('interface_subsets.csv',['panel','subset','n','old_ao','gate_ao'],exclusions)
    table('interface_systems.csv',['panel','system','n','static_ao','old_ao','naive_ao','gate_ao','gate_ptv'],models)
    compare=[]
    for panel,rows in result.items():
        for name in ['static_ao','old_ao','old_ptv','naive_ao','naive_ptv','pass_ao','pass_ptv','sources_ao','gate_ptv','gate_micro_ptv','gate_omit']:
            v=summarize(rows,name,'gate_ao')
            compare.append([panel,name]+v)
            print(panel,name,*v)
    table('interface_effects.csv',['panel','vs','gate_ao','n','swaps','wins','losses','task_delta_pp','lo_pp','hi_pp'],compare)
if __name__=='__main__':main()
