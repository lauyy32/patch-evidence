"""Cost experiment. Fixed target, pre-ordered sources, one independent purchase request at a time."""
from fractions import Fraction as F
from grade import boot,write
from run import *
from certificate import locked

def export(path):
    rows={}
    for k,t in load(path/'spring.gz').items():
        sets=[set(z[0][2]) for z in ordered(t,PAID)]
        rows[k]=[list(map(len,sets)),[len(a&b) for a,b in itertools.combinations(sets,2)]]
    dump(ROOT/'intersections.gz',rows)

def solve(pool,peers,valid,sets,mat,mode):
    c=[i for i in pool if valid[i]]
    if not c:return -1,0
    sub=[sets[i] for i in c]
    g=[[mat[i][j] for j in c] for i in c]
    rank=[(sum(row),-i) for i,row in enumerate(g)]
    score=[F(0)]*len(c)
    for b,j in enumerate(peers):
        if mode!='full':
            i=locked(sub,g,score,rank,len(peers)-b,mode)
            if i is not None:
                return c[i],b
        if valid[j]:
            score=[s+mat[i][j] for i,s in zip(c,score)]
    return c[max(range(len(c)),key=lambda i:(score[i],rank[i]))],len(peers)

def verify():
    pred=load(ROOT/'paid_pred.gz')
    slots=load(ROOT/'paid_slots.gz')
    ints=load(ROOT/'intersections.gz')
    # Set identity is determined by cardinalities and intersection size.
    tasks=[]
    for k,t in slots.items():
        n,inter=ints[k]
        mat=[[F(0)]*40 for _ in n]
        ids=[frozenset([i]) if s else frozenset() for i,s in enumerate(n)]
        for (i,j),a,b in zip(itertools.combinations(range(40),2),inter,t['sim']):
            if a==n[i]==n[j]:ids[j]=ids[i]
            mat[i][j]=mat[j][i]=F(a,max(1,n[i]+n[j]-a))
            assert float(mat[i][j])==b
        p=pred[k]
        others=[v['usd'] for h,v in slots.items() if pred[h]['fold']!=p['fold']]
        prior=np.array(others).reshape(-1,8,5).mean((0,2))
        costs=np.array(t['usd'])
        values=[]
        for a in range(8):
            pool=list(range(5*a,5*a+5))
            order=sorted(set(range(8))-{a},key=lambda j:prior[j])
            for j in range(5):
                peers=[5*i+j for i in order]
                (i,m),(b,u),(c,l)=[solve(pool,peers,t['valid'],ids,mat,mode) for mode in ('metric','unit','full')]
                assert i==b==c and m<=u<=l
                valid=[q for q in pool if t['valid'][q]]
                med=max(valid,key=lambda q:sum(mat[q][r] for r in valid)) if valid else -1
                price=lambda seq:costs[seq].sum()
                old=price(pool)
                v=t['y'][i] if i>=0 else 0
                values.append([v,v-(t['y'][med] if med>=0 else 0),old,price(peers[:l]),price(peers[m:l]),
                               price(peers[m:u]),l-m,u-m,m,u,l])
        tasks.append(dict(task=k,repo=p['repo'],**dict(zip(
            ('rate','delta_vs_repeat','target_usd','ref_usd','saved_usd','extra_usd','skips','extra_skips','metric_calls','unit_calls','full_calls'),
            np.mean(values,0)))))
    write(ROOT/'economy_tasks.csv',tasks)
    calc=boot([r['repo'] for r in tasks])
    effects=[dict(field=key,**calc(np.array([r[key] for r in tasks]))) for key in list(tasks[0])[2:]]
    write(ROOT/'economy_effects.csv',effects)
    for r in effects:
        print(r['field'],*(round(r[x],5) for x in ('delta','lo','hi','loo_min')),r['positive'],r['negative'])

if __name__=='__main__':
    if len(sys.argv)>1:export(Path(sys.argv[1]))
    verify()
