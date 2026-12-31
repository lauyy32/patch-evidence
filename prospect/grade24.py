"""Join the frozen predictions to held-out outcomes, without executing candidate code."""
import hashlib
import json,sys,csv,gzip
from collections import Counter,defaultdict
from stats24 import HERE,np,stats,write

LOCK='11ddde5075f2affd07273f806a4f3fadceb28d0675ab96535f97c5ef33dce24a'


def export(folder):
    from policy import load
    import io
    labels=json.loads((folder/'final.json').read_bytes())
    with open(HERE/'outcomes.jsonl.gz','wb') as raw,gzip.GzipFile(filename='',mode='wb',fileobj=raw,mtime=0) as f:
        for _,repo,t,z in load(folder/'external_inputs.gz'):
            rows=[]
            for k,ok,e,x,dt,seen in z:
                check,old,y,h,n,elapsed,present=labels.get(k,[0]*7)
                assert [check,old]==seen
                rows.append([ok,x[18],dt,check,old,y,h,n,elapsed,present])
            f.write((json.dumps([t,repo,rows],separators=(',',':'))+'\n').encode())


def bought(name,n):
    if name.startswith(('fixed_','reinvest_')):
        return list(range(8,12))+list(range(n-4))
    if name.startswith('mix'):
        return list(range(8,8+n//2))+list(range(n//2))
    if name.startswith('other'):
        return list(range(n))
    return list(range(8,8+n))


def grade(derived=False):
    if not derived:
        assert hashlib.sha256((HERE/'predictions.csv').read_bytes()).hexdigest()==LOCK
    with open(HERE/'predictions.csv',encoding='utf8') as f:pred=list(csv.DictReader(f))
    with gzip.open(HERE/'outcomes.jsonl.gz') as f:obs={t:(repo,z) for t,repo,z in map(json.loads,f)}
    assert len(pred)==len(obs)==(945 if derived else 979)
    data=defaultdict(lambda:defaultdict(list))
    checks=Counter()
    for p in pred:
        t=p['task']
        repo,z=obs[t]
        assert p['repo']==repo
        for key in ['strong4_all_omit','fixed_full']:
            other='strong4_tier_omit' if key.startswith('strong') else 'fixed_exact'
            assert p[key].split('/')[0]==p[other].split('/')[0]
        assert p['fixed_full'].split('/')[0]==p['fixed_pairwise'].split('/')[0]
        assert sorted(p['strong4_all_omit'].split('/')[2].split('.'))==sorted(p['four_omit_shared'].split('/')[2].split('.'))
        for name,entry in list(p.items())[2:]:
            raw,length,c=entry.split('/')
            i,n=int(raw),int(length)
            ix=bought(name,n)
            ask=list(map(int,c.split('.'))) if c else []
            assert set(ask)<=set(ix) and (i==-1 or (i in ix and z[i][0]))
            _,_,_,q,old,y,h,_,_,present=z[i] if i>=0 else [0]*10
            g=sum(z[j][2] for j in ix)
            e=sum(z[j][8] for j in ask)
            missing=sum(z[j][8]<=0 for j in ask)
            v=data[name]
            for k,x in dict(pass_rate=y,held=int(h==1),held_failed=int(h==-1),held_absent=int(h==0),
                            attempts=n,checks=len(ask),slots=n+len(ask),tokens=sum(z[j][1] for j in ix),
                            gen_sec=g,recorded_eval_sec=e,untimed=missing,sec=g+e,sensitivity=g+e+300*missing,
                            picked=i).items():
                v[k].append(x)
        checks['strong_single']+=z[8][5]
        checks['other_single']+=z[0][5]
        checks['missing_records']+=sum(not x[-1] for x in z)
    groups=[r['repo'] for r in pred]
    calc=stats(groups)
    methods=[]
    for name,m in data.items():
        methods.append(dict(method=name,solved=sum(m['pass_rate']),held_pass=sum(m['held']),
                held_fail=sum(m['held_failed']),held_unknown=sum(m['held_absent']),
                **{k:round(np.mean(v),6) for k,v in m.items() if k!='picked'}))
    write('summary.csv',methods)
    pairs=[]
    primary='strong4_tier_omit'
    for b in ['four_omit_shared','four_omit','four_direct_shared','strong4_pass_first',
              'strong4_all_ht','strong4_all_cover','strong4_contrast','best_omit','best_j','best_ht',
              'best_cover','best_direct','other_omit','mix_omit','mixed4_tier_omit','strong6_tier_omit',
              'best8_tier_omit','best8_tier_ht','reinvest_exact']:
        pairs.append((primary,b))
    pairs += [('strong4_all_omit','four_omit_shared'),('reinvest_exact','fixed_full'),
              ('reinvest_exact','reinvest_pairwise'),('fixed_exact','fixed_j'),
              ('fixed_cover','fixed_j'),('fixed_ht','fixed_j'),('best_omit','other_omit'),
              ('best8_tier_omit','best_omit')]
    effects=[]
    for a,b in pairs:
        for key in ('pass_rate','held'):
            x,y=[np.asarray(data[k][key])*100 for k in (a,b)]
            effects.append(dict(method=a,control=b,metric=key,fixes=sum(x>y),harms=sum(x<y),**calc(x,y)))
    write('effects.csv',effects)
    costs=[]
    for ctrl,method in [('fixed_full','fixed_exact'),('fixed_pairwise','fixed_exact'),
                        ('fixed_cover','fixed_exact'),('fixed_ht','fixed_exact'),
                        ('fixed_full','reinvest_exact'),('reinvest_pairwise','reinvest_exact'),
                        ('strong4_all_omit',primary),('best_omit',primary),('four_omit_shared','strong4_all_omit'),
                        ('best_omit','best8_tier_omit')]:
        for k in ('attempts','tokens','checks','slots','gen_sec','sec','sensitivity'):
            x,y=[np.asarray(data[m][k]).round(6) for m in (ctrl,method)]
            costs.append(dict(method=method,control=ctrl,metric=k,total=round(sum(x-y),5),
                         fewer=sum(x>y),more=sum(x<y),**calc(x,y)))
    write('cost.csv',costs)
    subsets=[]
    for b in ['best_omit','four_omit_shared','strong4_pass_first']:
        for outcome in ['pass_rate','held']:
            x,y=[np.array(data[k][outcome]) for k in (primary,b)]
            for label,mask in [('both_explicit',np.maximum(data[primary]['held_absent'],data[b]['held_absent'])==0),
                               ('all',np.ones(len(x),bool))]:
                if mask.sum():
                    subsets.append(dict(control=b,endpoint=outcome,subset=label,**stats(np.asarray(groups)[mask])(100*x[mask],100*y[mask])))
    write('sensitivity.csv',subsets)
    print(dict(checks))


if __name__=='__main__':
    if len(sys.argv)>1:
        from pathlib import Path
        export(Path(sys.argv[1]))
    grade()
