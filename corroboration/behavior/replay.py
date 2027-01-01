"""Reconstruct R27 source-vote trial. No model, source archive or Docker required."""
from collections import Counter,defaultdict
import csv,json,random,statistics as stats
from launch import D,live,fresh,IMAGE

pools,cohort,features,obs,base,plans,extra=map(live.read,
    ['pools','cohort','features','obs','base19','plans','extra_obs'])
old={r['task']:r for r in json.loads((live.D/'live.json').read_bytes())}
batch=json.loads((D/'supplement.json').read_bytes())
assert batch['image']==IMAGE
new={r['task']:r for r in batch['runs']}
assert len(new)==len(batch['runs'])==42 and len(old)==50
assert set(new)=={t for t,qs in live.panels() if fresh(t)[0]}

def build():
    """For each source, signature 0 is pre-fix, signatures 1..k are candidates."""
    multiple,individual,deepseek=[],[],[]
    for t,qs in live.panels():
        groups=[]
        for data,generator in [(old,live.amplify),(new,fresh)]:
            source,n,m=generator(t)
            signatures=['']*(len(qs)+1)
            if source:
                rec=data[t]
                assert (rec['hash'],rec['n'],rec['new'])==(live.digest(source),n,m)
                keys=['base']+[q['h'] for q in qs]
                assert set(rec['observations'])==set(keys)
                signatures=[rec['observations'][k] for k in keys]
                assert all(len(s)==n+m and set(s)<=set('PF?') for s in signatures)
            if data is old:groups.append(signatures)
            else:groups.extend(([s[:n] for s in signatures],[s[n:] for s in signatures]))
        multiple.append((t,'multi',qs,groups))
        for model,qs in pools[t]['target'].items():
            def archive(B,O,J):
                return [''.join(B[j] for j in J)]+[
                    ''.join(O[q['h']][j][0] for j in J) if q['h'] in O else '?'*len(J)
                    for q in qs]
            g=[archive(base[t],obs[t],plans[t][model]['sets']['all'])]
            individual.append((t,model,qs,g))
            if model=='deepseek-v4-flash':
                g=g.copy()
                for arm in ['blind','directed']:
                    B,O=extra[arm][t]
                    g.append(archive(B,O,range(len(B))))
                deepseek.append((t,model,qs,g))
    assert tuple(map(len,(multiple,individual,deepseek)))==(55,643,54)
    assert [sum(len(r[2]) for r in data) for data in (multiple,individual)]==[435,3120]
    return {'multi':multiple,'single':individual,'flash':deepseek}

def overlap(X):
    scores=defaultdict(list)
    for i,x in enumerate(X):
        ys=[y for j,y in enumerate(X) if i!=j]
        pairs=[(len(x&y),len(y)) for y in ys]
        a=len(x)
        s=sum(h for h,b in pairs)
        d=sum(b for h,b in pairs)
        diff=len(ys)*a-s
        f=Counter(k for y in ys for k in y)
        values={
            'ao':sum(h/max(1,b)*(h/max(1,a))**0.3 for h,b in pairs)/max(1,len(ys)),
            'ptv':sum(h/(b+0.3*(a-h) or 1) for h,b in pairs)/max(1,len(ys)),
            'jac':sum(h/(b+a-h or 1) for h,b in pairs)/max(1,len(ys)),
            'micro_ptv':s/(d+0.3*diff or 1),
            'micro_jac':s/(d+diff or 1),
            'omit':sum(f[k]**2 for k in x)/max(1,sum(n*n for n in f.values()))
        }
        for k,v in values.items():scores[k].append(round(v,12))
    return scores

def tier(s):
    return -1 if 'F' in s else 2 if s and set(s)=={'P'} else int('P' in s)

def votes(groups,anchor,i):
    """One signed vote per source, regardless of number of same-direction tests."""
    net=0
    for g in groups:
        pairs=list(zip(g[0],g[anchor+1],g[i+1]))
        if ('P','P','F') in pairs:return -100
        net+=int(('F','F','P') in pairs)-int(('F','P','F') in pairs)
    return net

def choose(row):
    t,model,qs,groups=row
    X=[set(features[t][q['h']]) for q in qs]
    ranks=overlap(X)
    S=[''.join(col) for col in zip(*groups)][1:]
    T=list(map(tier,S))
    picks={}
    for name,vals in ranks.items():
        order=sorted(range(len(qs)),key=lambda i:-vals[i])
        leader=picks[name]=order[0]
        def rank(fn):
            return max(order,key=fn)
        picks['old_'+name]=rank(lambda i:tier(groups[0][i+1]))
        best=picks['tier_'+name]=rank(T.__getitem__)
        picks['count_'+name]=rank(lambda i:S[i].count('P'))
        picks['g1_'+name]=best if T.count(T[best])>=2 else leader
        V=[votes(groups,leader,i) for i in range(len(qs))]
        for k in (1,2):
            picks['vote'+str(k)+'_'+name]=rank(lambda i:V[i] if V[i]>=k else 0)
    return picks

def summarize(rows, anchor, candidate):
    by_task=defaultdict(list); wins=losses=swaps=total=0
    for t,m,qs,decisions,y in rows:
        a,b=decisions[anchor],decisions[candidate]
        total+=y[b]
        diff=int(y[b])-int(y[a])
        wins+=diff>0
        losses+=diff<0
        swaps+=a!=b
        by_task[t].append(diff)
    repo=defaultdict(list)
    for t,diffs in by_task.items():repo[cohort[t]['repo']].append(stats.mean(diffs))
    r=[(sum(repo[k]),len(repo[k])) for k in sorted(repo)]
    macro=sum(v for v,n in r)/len(by_task)
    lo=hi=0
    if wins+losses:
        rng=random.Random(2401)
        draws=[]
        for _ in range(10000):
            n=0; numerator=0.
            for _ in range(len(r)):
                val,count=r[rng.randrange(len(r))]
                numerator+=val
                n+=count
            draws.append(numerator/n)
        draws.sort()
        lo,hi=draws[249],draws[9749]
    return [total,len(rows),swaps,wins,losses,*[round(v*100,4) for v in [macro,lo,hi]]]

def table(name,header,records):
    with (D/name).open('w',encoding='utf8',newline='') as out:
        w=csv.writer(out,lineterminator='\n')
        w.writerow(header);w.writerows(records)

def score(data,chooser=choose):
    choices={panel:[(t,m,qs,chooser((t,m,qs,g))) for t,m,qs,g in rows] for panel,rows in data.items()}
    labels=live.read('labels')
    return {panel:[(t,m,qs,d,[labels[q['t']] for q in qs]) for t,m,qs,d in rows] for panel,rows in choices.items()}

def main():
    trials=score(build())
    records=[];decisions=[];deltas=[]
    methods=list(trials['multi'][0][3])
    for panel,rows in trials.items():
        for t,m,qs,d,y in rows:
            decisions.append([panel,t,m,*d.values()])
            for name in ['old_ao','tier_ao','vote2_ao','vote1_ao','count_ao']:
                i,j=d['ao'],d[name]
                if i!=j:deltas.append([panel,t,m,name,i,j,int(y[i]),int(y[j])])
        for name in methods:
            if panel=='single' and name.startswith('vote2'):continue
            vals=summarize(rows,'ao',name)
            records.append([panel,'ao',name]+vals)
            if name.endswith('ao') or name in ('ptv','jac'):
                print(panel,name,*vals)
        if panel!='single':
            for name in ['old_ao','tier_ao','count_ao','g1_ao','vote1_ao']:
                records.append([panel,name,'vote2_ao']+summarize(rows,name,'vote2_ao'))
    table('summary.csv',['panel','reference','method','correct','n','swaps','wins','losses','task_delta_pp','lo_pp','hi_pp'],records)
    table('decisions.csv',['panel','task','model']+methods,decisions)
    table('swaps.csv',['panel','task','model','method','ao_slot','new_slot','before','after'],deltas)

if __name__=='__main__':main()
