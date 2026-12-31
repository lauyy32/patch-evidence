"""Post hoc stress test, with a stronger triangle-only baseline and explicit rival witnesses."""
from replay import *
from refine import tests
import io
def main():
    with gzip.open(ROOT/'decisions.csv.gz','rt') as f:
        table={(z['group'],z['task'],z['plan'],int(z['rotation']),z['method']):z for z in csv.DictReader(f)}
    tasks=[];result=[];cost=[];diag=[];out=[]
    for tag in ('paid','multi','reserve'):
        for k,t,h,_,y,repo in inputs(tag):
            for plan,sources in schedule(h).items():
                for name in (['plain'] if plan=='repeat' else ['prior','plain']):
                    steps=[]
                    priors=[(len(sources)-1)*F(str(h[i] if name=='prior' else 0)) for i in sources]
                    for j in range(5):
                        ix=[5*i+(j+sources[:l].count(i))%5 for l,i in enumerate(sources)]
                        sets=[t[i] for i in ix]
                        def rec(m):return table[tag,k,plan,j,name+'_'+m]
                        ref=int(rec('full')['slot'])
                        hit={}
                        final_reason=''
                        for z in range(1,len(ix)+1):
                            why=tests(sets[:z],priors)
                            if z==len(ix)-1:final_reason=why
                            if why in ['unit_new','cover','atoms','classes','full']:
                                b=state(sets[:z],priors)[0]
                                assert (ix[b] if b>=0 else -1)==ref
                                for m in ('classes','atoms','cover'):
                                    hit.setdefault(m,z)
                                    if m==why:break
                        hit['full']=len(ix)
                        # The best certified rule may combine both implementations.
                        hit['cover']=min(hit['cover'],int(rec('triangle')['calls']))
                        hit['atoms']=min(hit['atoms'],int(rec('atoms')['calls']),hit['cover'])
                        hit['classes']=min(hit['classes'],hit['atoms'])
                        v=[hit[m] for m in ('full','cover','atoms','classes')]
                        assert v==sorted(v,reverse=True)
                        fees=[sum(y['usd'][b] for b in ix[:n]) if tag=='paid' else 0 for n in v]
                        steps.append(v+fees)
                        out.append([tag,k,plan,name,j,ref,*v,final_reason])
                    names=['full','cover','atoms','classes']
                    tasks.append(dict(group=tag,task=k,repo=repo,plan=plan,score=name,
                        **dict(zip(names+['usd_'+s for s in names],np.mean(steps,0)))))
        print(tag,flush=True)
    for tag,plan,name in sorted(set((x['group'],x['plan'],x['score']) for x in tasks)):
        rr=[x for x in tasks if (x['group'],x['plan'],x['score'])==(tag,plan,name)]
        calc=boot([x['repo'] for x in rr])
        for metric in (['calls','usd'] if tag=='paid' else ['calls']):
            d='' if metric=='calls' else 'usd_'
            for a,b in [('full','classes'),('cover','classes'),('atoms','classes')]:
                av=np.array([v[d+a] for v in rr])
                bv=np.array([v[d+b] for v in rr])
                result.append(dict(group=tag,plan=plan,score=name,unit=metric,base=a,method=b,base_mean=av.mean(),
                              mean=bv.mean(),**calc(av-bv)))
    write(ROOT/'refined.csv',result)
    buf=io.StringIO()
    csv.writer(buf,lineterminator='\n').writerows([['group','task','plan','score','rotation','slot','full','cover','atoms','classes','last_reason']]+out)
    (ROOT/'prefix.csv.gz').write_bytes(gzip.compress(buf.getvalue().encode(),mtime=0))

if __name__=='__main__':main()
