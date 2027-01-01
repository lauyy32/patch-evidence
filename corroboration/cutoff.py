"""Reproduce exact project-wise review sets and count actual set intersections."""
import sys,random
from common import D,save
from controller import review,select
sys.path.insert(0,str(D/'safety'))
from grade import queues

def verify():
    rng=random.Random(20270101)
    for j in range(260):
        data=[(rng.randrange(3),i,set(rng.sample(range(8),rng.randrange(9)))) for i in range(j%18)]
        for second in (True,False):
            for p in [0,10,20,30,51,100]:
                ans,n,total=review(data,p,mode='full',second=second)
                assert n==total
                for kind in ('size','unit'):
                    s,m,_=review(data,p,mode=kind,second=second)
                    assert ans==s and m<=n
    assert select([None,None])==(-1,[])
    assert select([set(),set()],lambda i:i)==(1,[0,1])

def run():
    allq=queues()
    rows=[]
    for g in ('pv','base','vpp','boot','joint'):
        for p in (10,20,30):
            for second in (False,True):
                total=wrong=approved=used=baseline=0
                for project,z in allq[g].items():
                    data=[(r['task'],r['id'],r['x']) for r in z]
                    ans,n,m=review(data,p,mode='full',second=second)
                    ref,b,_=review(data,p,mode='unit',second=second)
                    our,h,_=review(data,p,mode='size',second=second)
                    assert n==m and ans==ref==our
                    total+=n
                    baseline+=b
                    used+=h
                    wrong+=sum(r['bad'] for r in z if r['id'] not in ans)
                    approved+=len(z)-len(ans)
                rows.append(dict(group=g,pct=p,score='robust' if second else 'ao_mass',approved=approved,
                                 wrong=wrong,pairs=total,unit=baseline,size=used,skipped=total-used,
                                 saved_pct=round(100*(1-used/total),3),differences=0))
    save('cutoff.csv',rows)
if __name__=='__main__':verify();run()
