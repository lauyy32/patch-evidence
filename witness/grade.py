"""Only the import-labels stage opens upstream outcome columns. Replay needs stdlib only."""
from pipeline import *
import os,csv,io,extension
from statistics19 import compute,COMPARATORS
def guard():
    if not __debug__:raise RuntimeError('requires assertions')
    run('verify')
    extension.main('verify')
    check('audit.lock')
def obtain():
    from assemble import rows,files
    expected=load('input_hashes.json')
    for path in files():assert sha(path.read_bytes())==expected[path.name]
    wanted={a['t']:(k,s,a['i']) for k,g in test().items() for s,pool in g['target'].items() for a in pool}
    assert len(wanted)==3120
    outcomes={}
    for t in rows('trajectory_id instance_id agent_config_id run_index resolved'.split()):
        key=t['trajectory_id']
        if key not in wanted:continue
        assert key not in outcomes and wanted[key]==(t['instance_id'],t['agent_config_id'].split('/')[1],t['run_index'])
        outcomes[key]=t['resolved']
    invalid=[k for k in wanted if type(outcomes.get(k)) not in (int,bool) or outcomes[k] not in (0,1)]
    if invalid:
        dump('invalid.json',invalid)
        raise ValueError('missing/nonbinary, stop and audit '+str(len(invalid)))
    return {k:bool(v) for k,v in outcomes.items()}
def score(y):
    pp=load('picks.json');d=load('cohort.json');pools=test()
    assert set(y)=={a['t'] for g in pools.values() for group in g['target'].values() for a in group}
    main=compute(d,pools,pp,y)
    for k,v in load('sensitivity.json').items():
        for s,variants in v.items():pp[k][s].update(variants)
    sensitivity=compute(d,pools,pp,y)
    s=extension.SYSTEM
    sub=load('extra_picks.json')
    for k,v in sub.items():
        m=v[s]
        m.update(guide=m['directed'],original=pp[k][s]['guide'],direct=pp[k][s]['direct'])
    narrow={k:{'target':{s:pools[k]['target'][s]}} for k in sub}
    diagnostic=compute({k:d[k] for k in sub},narrow,sub,y)
    for v in sub.values():v[s]['guide']=v[s]['blind']
    blind=compute({k:d[k] for k in sub},narrow,sub,y)
    return main,sensitivity,diagnostic,blind
def table(rows):
    stream=io.StringIO()
    w=csv.DictWriter(stream,fieldnames=rows[0].keys(),lineterminator='\n')
    w.writeheader();w.writerows(rows)
    return stream.getvalue().encode()
def comparisons(x,dest,filter_names=None):
    result=[]
    for key in ('guide_vs','vs_medoid'):
        for name,v in x[key].items():
            if key=='vs_medoid' and name=='guide':continue
            # In panel tables "guide" aliases the arm named by dest.
            if key=='vs_medoid' and name==dest and dest in ('directed','blind'):continue
            if filter_names is not None and name not in filter_names:continue
            r={col:v[col] for col in ('left','right','repos','tasks','pools','left_resolved','right_resolved','left_macro','right_macro','changed','rescues','losses','delta','loo_min','loo_max','positive_repos','zero_repos','negative_repos')}
            if dest in ('directed','blind'):
                for key2 in ('left','right'):
                    if r[key2]=='guide':r[key2]=dest
                if r['left']==r['right']:continue
            r.update(lo95=v['ci95'][0],hi95=v['ci95'][1])
            result.append(r)
    return table(result)
def artifacts(y):
    main,sens,directed,blind=score(y)
    a={'effects.csv':comparisons(main,'main'),'sensitivity.csv':comparisons(sens,'audit',set(sens['methods'])-set(main['methods'])),
       'directed.csv':comparisons(directed,'directed'),'blind.csv':comparisons(blind,'blind')}
    for name in ['repo','system']:
        data=[]
        for comp in list(COMPARATORS)+['all','direct']:
            for group,row in main['guide_vs'][comp]['by_'+name].items():
                data.append({name:group,'comparator':comp,**row})
        a['by_'+name+'.csv']=table(data)
    from diagnosis import diagnose
    a.update(diagnose(y))
    digest={k:main[k] for k in ('audit','bootstrap','criteria')}
    digest['panel']=directed['audit']
    a['summary.json']=(json.dumps(digest,indent=2,sort_keys=True)+'\n').encode()
    return a
def main(stage):
    guard()
    if stage=='import-labels':
        assert not P('labels.json').exists()
        dump('labels.json',obtain())
        print('Imported',len(load('labels.json')))
        return
    if stage=='verify':check('results.lock')
    elif stage!='score':raise ValueError(stage)
    a=artifacts(load('labels.json'))
    if stage=='score':
        assert not P('results.lock').exists()
        for f,b in a.items():P(f).write_bytes(b)
        seal('results.lock','pred.lock extra.lock audit.lock labels.json grade.py diagnosis.py '+' '.join(a))
    else:
        for f,b in a.items():assert P(f).read_bytes()==b,f
    print(a['summary.json'].decode())
    print('OK',stage,len(a),'files')
if __name__=='__main__':
    os.chdir(P(__file__).resolve().parent)
    main(sys.argv[1])
