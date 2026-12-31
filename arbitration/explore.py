"""Post hoc: preserve a specified full policy while buying fewer ballots."""
from certificate import elect,last
from grade import boot,write
from run import *
from collections import defaultdict
import csv
def check(path,root):
    summary=[];rows=[]
    def summarize(tag,mode,r):
        calc=boot([v['repo'] for v in r])
        for field in ('metric','unit','cost_saved','token_saved','cost_total','calls','cost_delta','calls_delta','net_stop'):
            if field in r[0]:
                summary.append(dict(group=tag,mode=mode,field=field,**calc(np.array([x[field] for x in r]))))
        rows.extend(r)
    for tag in ('multi','reserve','paid'):
        paid=tag=='paid'
        g='spring' if paid else tag
        raw=load(path/(g+'.gz'))
        names=PAID if paid else SHARED
        pred=load(root/(tag+'_pred.gz'))
        slots=load(root/(tag+'_slots.gz'))
        r=[];strong=[]; bank=[]
        for k,t in raw.items():
            p=pred[k];h=p['history']
            winner=int(np.argmax(h))
            zs=ordered(t,names)
            y=slots[k]['y']
            sel=p['table']['all_priority'][1]
            records=[];lead=[]
            sets=[set(z[0][2]) if z[0][0] else None for z in zs]
            for number,pool in enumerate(design(8)):
                i=pool[0]//5
                a=pool[4]//5
                if i==a:continue
                valid=[j for j in pool[:4] if sets[j] is not None]
                prefix=[sets[j] for j in valid]
                picks=[]
                for rule in ('metric','unit'):
                    b=last(prefix,h[i],h[a],rule)
                    if b is not None:
                        assert valid[b]==pool[sel[number]],(k,pool,valid[b],sel[number])
                    picks.append(int(b is not None))
                m,u=picks
                assert m>=u
                cost=zs[pool[4]][1][0] if paid else 0.
                final=y[pool[sel[number]]]
                old=y[pool[p['table']['all_incumbent'][1][number]]]
                val=dict(metric=m,unit=u,calls_delta=m-u,cost_delta=cost*(m-u),cost_saved=cost*m,
                    token_saved=zs[pool[4]][1][1]*m,cost_total=sum(zs[j][1][0] for j in pool) if paid else 0.,
                    calls=5,net_stop=final-old,rate=final)
                records.append(val)
                if i==winner:lead.append(val)
            for group,mode,values in [(r,'all',records),(strong,'strong',lead)]:
                group.append(dict(group=tag,task=k,repo=t['repo'],mode=mode,
                    **{s:np.mean([v[s] for v in values]) for s in values[0]}))
            # Deployment alternative. Five eligible historical-strong attempts, one ballot
            # per other source, lexical order. Every attempt is charged, including invalids.
            target=[j for j in range(winner*5,winner*5+5) if sets[j] is not None]
            ext=[j*5 for j in sorted(range(8),key=lambda a:names[a]) if j!=winner]
            price=lambda j:zs[j][1][0] if paid else 0.
            if target:
                ballots=[lambda j=j:sets[j] for j in ext]
                res=[elect([sets[j] for j in target],ballots,rule) for rule in ('metric','unit','full')]
                assert len({v[0] for v in res})==1
                m,u,_=[v[1] for v in res]
                final=y[target[res[0][0]]]
            else:
                m=u=7;final=0
            bank.append(dict(group=tag,task=k,repo=t['repo'],mode='panel',metric=7-m,unit=7-u,calls_delta=u-m,
                    cost_delta=sum(map(price,ext[m:u])),cost_saved=sum(map(price,ext[m:])),
                    token_saved=sum(zs[j][1][1] for j in ext[m:]),
                    cost_total=sum(map(price,ext+list(range(winner*5,winner*5+5)))),calls=12,
                    net_stop=final-np.mean([y[winner*5+j] for j in p['table']['repeat_center'][1]]),rate=final))
        for group in (r,strong,bank):summarize(tag,group[0]['mode'],group)

    # Round 20 deployment. Precomputed voters only for the offline counterfactual.
    original=list(csv.DictReader((ROOT.parent/'selection/predictions.csv').open(encoding='utf8')))
    tasks=load(path/'multi.gz')
    saved={}
    for k,t in tasks.items():
        saved[k]={}
        for a,series in t['slots'].items():
            ok=[(j,set(z[0][2])) for j,z in enumerate(series) if z[0][0]]
            saved[k][a]=(ok,ok[0][0]+1 if ok else 5)
    grouped=defaultdict(list)
    for row in original:
        k,a=row['task'],row['system']
        tgt=saved[k][a][0]
        peers=[s for s in sorted(saved[k]) if s!=a]
        callbacks=[lambda s=s:saved[k][s][0][0][1] if saved[k][s][0] else None for s in peers]
        ans=[elect([x for j,x in tgt],callbacks,rule,7) for rule in ('metric','unit','full')]
        assert all(tgt[i][0]==int(row['consensus']) for i,q in ans),(k,a,ans)
        cost=[saved[k][s][1] for s in peers]
        m,u,_=[q for i,q in ans]
        assert m<=u
        grouped[k].append([sum(cost[m:]),sum(cost[u:]),sum(cost[m:u]),sum(cost),15-m,15-u])
    rr=[]
    for k,x in grouped.items():
        rr.append(dict(group='r20',task=k,repo=tasks[k]['repo'],mode='bank',pools=len(x),
            **dict(zip(['metric','unit','calls_delta','calls','voters','unit_voters'],np.mean(x,0)))))
    summarize('r20','bank',rr)
    print('r20',len(original),np.sum([np.sum(x,0) for x in grouped.values()],0))
    for record in rows:
        for field in sorted(set().union(*(r.keys() for r in rows))-record.keys()):
            record[field]=''
    write(root/'certificate_tasks.csv',rows)
    write(root/'certificate_effects.csv',summary)

if __name__=='__main__':
    check(Path(sys.argv[1]),ROOT)
