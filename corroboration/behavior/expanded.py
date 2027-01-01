"""Expanded transfer, with and without the six interface cards."""
from replay import (D,live,IMAGE,fresh,json,defaultdict,Counter,build,choose,score,
                    tier,summarize,table,new,stats,cohort)
from intervention import channel,add_controls
from extend import targets

def expanded():
    batch=json.loads((D/'expanded.json').read_bytes())
    assert batch['image']==IMAGE
    extra={r['task']:r for r in batch['runs']}
    assert len(extra)==len(batch['runs'])==42 and set(extra)==set(new)
    for t,qs in targets():
        r=extra[t]
        assert set(r['observations'])=={'base'}|{q['h'] for q in qs}
        assert r['hash']==new[t]['hash']==live.digest(fresh(t)[0])
        assert (r['n'],r['new'])==(2,2)
        assert all(len(s)==4 and set(s)<=set('PF?') for s in r['observations'].values())
    data=build()
    single=[]
    for t,m,qs,groups in data['single']:
        if t in extra:
            A=new[t]['observations'];B=extra[t]['observations']
            assert set(A)&set(B)=={'base'}
            obs={**A,**B}
            obs['base']=''.join(a if a==b else '?' for a,b in zip(A['base'],B['base']))
            lines=[obs[k] for k in ['base']+[q['h'] for q in qs]]
        else:lines=['']*(len(qs)+1)
        single.append((t,m,qs,groups+[[s[:2] for s in lines],[s[2:] for s in lines]]))
    return {'single':single,'multi':data['multi']}

def compare(row):
    t,m,qs,g=row
    source=t,m,qs,g[:-1]
    interfaces=channel(row)
    out=choose(source)
    for k,v in interfaces.items():
        if k.startswith(('naive_', 'pass_', 'sources_', 'gate_')):
            out['all_'+k]=v
    # Per-source ablations. "card" supplements the original witness with one arm.
    for arm,idx in [('blind',1),('directed',2)]:
        a=choose((t,m,qs,[g[0],g[idx]]))
        for name in ('ao','ptv','micro_ptv'):
            for family in ('tier','count'):
                k=family+'_'+name
                out[arm+'_'+k]=a[k]
                accept='F' in g[-1][0] and '?' not in g[-1][0] and 'PPPP' in g[-1][1:]
                out['gate_'+arm+'_'+k]=interfaces['gate_'+name] if accept else a[k]
    return out

def main():
    trials=score(add_controls(expanded(),all_sources=True),compare)
    records=[];effects=[];by_model=[];decisions=[]
    for panel,rows in trials.items():
        for name in rows[0][3]:
            by_task=defaultdict(list)
            for t,m,qs,d,y in rows:by_task[t].append(y[d[name]])
            records.append([panel,name,sum(y[d[name]] for t,m,qs,d,y in rows),len(rows),
                       round(100*stats.mean(map(stats.mean,by_task.values())),4)])
        for m in sorted({r[1] for r in rows}):
            group=[r for r in rows if r[1]==m]
            by_model.append([panel,m,len(group),*[
                sum(y[d[k]] for t,m,qs,d,y in group) for k in KEYS]])
        for t,m,qs,d,y in rows:
            decisions.append([panel,t,m,*[d[k] for k in KEYS]])
        for method in ('tier_ao','all_gate_ao'):
            for ref in ('ao','old_ao','tier_ao','count_ao','tier_ptv','count_ptv',
                        'all_naive_ao','all_pass_ao','all_sources_ao','all_gate_ptv','all_gate_micro_ptv'):
                if method==ref:continue
                effects.append([panel,ref,method]+summarize(rows,ref,method))
    table('expanded_summary.csv',['panel','method','correct','n','task_pct'],records)
    table('expanded_effects.csv',['panel','reference','method','correct','n','swaps','wins','losses','delta_pp','lo_pp','hi_pp'],effects)
    table('expanded_systems.csv',['panel','model','n',*KEYS],by_model)
    table('expanded_decisions.csv',['panel','task','model',*KEYS],decisions)

KEYS=['ao','old_ao','blind_tier_ao','directed_tier_ao','tier_ao','tier_ptv','vote2_ao',
      'count_ao','all_naive_ao','all_pass_ao','all_sources_ao','all_gate_ao',
      'all_gate_ptv','all_gate_micro_ptv','all_gate_all_ao']
if __name__=='__main__':main()
