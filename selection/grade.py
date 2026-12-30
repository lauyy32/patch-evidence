"""Grade a locked table. No fitting. Pure standard library."""
import csv, gzip, io, json, sys
from collections import defaultdict, Counter
from prepare import ROOT, exclusions
from outcomes import check
sys.path.insert(0,str(ROOT.parent/'witness'))
from statistics19 import Row, _groups, _rate, _paired, _Draws

PRIMARY=('medoid','local_edits','consensus','panel_sim','panel_point')
METHODS='first medoid shortest consensus green surface history events local_edits local panel simple point full panel_sim panel_point'.split()
METRICS='left right repos tasks pools left_resolved right_resolved left_macro right_macro changed rescues losses delta loo_min loo_max positive_repos zero_repos negative_repos lo95 hi95'.split()

def read(name):
    with gzip.open(ROOT/name,'rt',encoding='utf8') as f:
        return list(csv.DictReader(f))

def records():
    labels=read('test_y.csv.gz')
    y={r['id']:int(r['resolved']) for r in labels}
    assert len(y)==len(labels) and set(y.values())=={0,1}
    places=defaultdict(dict)
    seen=set()
    lang={}
    repeated=defaultdict(list)
    same_pool=defaultdict(list)
    metadata={}
    blocked=exclusions()
    for r in read('test.csv.gz'):
        k,s,i,t=r['task'],r['system'],int(r['run']),r['id']
        assert t not in seen and i not in places[k,s] and r['repo'].lower() not in blocked
        seen.add(t)
        assert lang.setdefault(k,r['language'])==r['language']
        assert metadata.setdefault(k,r['repo'])==r['repo']
        repeated[k,r['patch']].append(y[t])
        same_pool[k,s,r['patch']].append(y[t])
        places[k,s][i]=y[t]
    assert set(y)==seen
    with (ROOT/'predictions.csv').open(encoding='utf8') as f:
        rows=[]
        for p in csv.DictReader(f):
            k,s=p.pop('task'),p.pop('system')
            pool=places.pop((k,s))
            assert set(p)==set(METHODS) and len(pool)>=2
            order=sorted(pool)
            rows.append(Row(k,metadata[k],s,{m:order.index(int(p[m])) for m in METHODS},
                            [pool[j] for j in order]))
    assert not places
    def repeats(groups):
        multi=[v for v in groups.values() if len(v)>1]
        return dict(groups=len(multi),positions=sum(map(len,multi)),conflicts=sum(len(set(v))>1 for v in multi))
    flow=json.loads((ROOT/'test_flow.json').read_bytes())
    assert (len(metadata),len(set(metadata.values())),len(rows),len(seen))==tuple(flow[k] for k in ['tasks','repos','pools','positions'])
    audit=dict(flow=flow,same_text_task=repeats(repeated),same_text_pool=repeats(same_pool),
               any_winner=sum(any(r.outcomes) for r in rows),
               mixed=sum(len(set(r.outcomes))>1 for r in rows))
    return rows,lang,audit

def table(data):
    f=io.StringIO()
    writer=csv.DictWriter(f,fieldnames=list(data[0]),lineterminator='\n')
    writer.writeheader()
    writer.writerows(data)
    return f.getvalue().encode()

def results():
    rows,lang,audit=records()
    draws=_Draws([len({r.task for r in g}) for g in _groups(rows,'repo').values()])
    effects,detail,systems,langs=[],[],[],[]
    pairs=[('panel',m) for m in METHODS if m!='panel']
    pairs.extend([('local','medoid'),('local','local_edits'),('full','panel_sim'),
                  ('panel_point','consensus'),('panel_sim','consensus'),('consensus','medoid')])
    checks={}
    for a,b in pairs:
        z=_paired(rows,a,b,draws)
        z['lo95'],z['hi95']=z['ci95']
        effects.append({k:z[k] for k in METRICS})
        if a!='panel' or b not in PRIMARY:
            continue
        checks[b]=bool(z['lo95']>0 and z['loo_min']>0)
        for level,dest in [('repo',detail),('system',systems)]:
            for key,v in z['by_'+level].items():
                dest.append({'right':b,level:key,**v})
        for language in sorted(set(lang.values()))+['all_except_python']:
            sub=[r for r in rows if (lang[r.task]!='python' if language=='all_except_python' else lang[r.task]==language)]
            l,r=_rate(sub,a),_rate(sub,b)
            langs.append(dict(right=b,language=language,tasks=l['tasks'],pools=l['pools'],repos=l['repos'],
                              left_passed=l['resolved'],right_passed=r['resolved'],delta=l['macro']-r['macro']))
    audit['stable']=checks
    audit['independent']=all(checks.values())
    audit['rates']={m:_rate(rows,m) for m in METHODS}
    return {'effects.csv':table(effects),'by_repo.csv':table(detail),'by_system.csv':table(systems),
            'by_language.csv':table(langs),'summary.json':(json.dumps(audit,sort_keys=True,indent=2)+'\n').encode()}

def main(mode):
    if not __debug__:
        raise RuntimeError('assertions required')
    check('design.lock')
    check('predictions.lock')
    if mode=='verify':
        check('results.lock')
    for k,v in results().items():
        if mode=='write':
            with (ROOT/k).open('xb') as f:
                f.write(v)
        assert (ROOT/k).read_bytes()==v,k
    print('OK',mode,'locked choices and clustered statistics')

if __name__=='__main__':
    main(sys.argv[1] if len(sys.argv)>1 else 'verify')
