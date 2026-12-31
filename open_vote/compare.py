"""Common-price truncation sensitivity and cross-check against deployed prefix logic."""
from replay import *
from refine import advanced

def main():
    with gzip.open(ROOT/'prefix.csv.gz','rt') as f:
        locked={(x['group'],x['task'],x['plan'],x['score'],int(x['rotation'])):
                (int(x['slot']),int(x['classes'])) for x in csv.DictReader(f)}
    totals=defaultdict(list)
    reports=[]
    for tag in ('paid','multi','reserve'):
        for k,t,h,_,y,repo in inputs(tag):
            for plan,sources in schedule(h).items():
                for name in (['plain'] if plan=='repeat' else ['prior','plain']):
                    priors=[(len(sources)-1)*F(str(h[i] if name=='prior' else 0)) for i in sources]
                    rows=[]
                    for j in range(5):
                        ix=[5*i+(j+sources[:l].count(i))%5 for l,i in enumerate(sources)]
                        pts=[t[b] for b in ix]
                        stop,paid=advanced([lambda v=v:v for v in pts],
                                         [h[b] for b in sources] if name=='prior' else None)
                        assert (ix[stop] if stop>=0 else -1,paid)==locked[tag,k,plan,name,j]
                        if tag!='paid':continue
                        costs=np.asarray([y['usd'][i] for i in ix])
                        feasible=int(np.sum(costs.cumsum()<=10))
                        ref,_=state(pts[:feasible],priors)
                        pick,_=state(pts[:min(feasible,paid)],priors)
                        if feasible>=paid:assert pick==ref==stop
                        assert pick==ref
                        # An interrupted call consumes the remaining simulated allowance.
                        rows.append([y['y'][ix[pick]] if pick>=0 else 0,
                              min(10,costs.sum()),min(10,costs[:paid].sum()),int(feasible<len(ix))])
                    if rows:totals[plan,name].append(np.mean(rows,0))
    calc=boot([r[-1] for r in inputs('paid')])
    for (plan,name),rows in totals.items():
        mat=np.asarray(rows)
        diff=mat[:,0]-np.asarray(totals['repeat','plain'])[:,0]
        reports.append(dict(plan=plan,score=name,rate=mat[:,0].mean(),unpruned_usd=mat[:,1].mean(),
            stopped_usd=mat[:,2].mean(),over_cap=mat[:,3].mean(),**calc(diff)))
    write(ROOT/'cap.csv',reports)
    print('Checked',len(locked),'lazy schedules')
if __name__=='__main__':main()
