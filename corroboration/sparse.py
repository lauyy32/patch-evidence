"""Matched direct query caps on the same six triggered tasks. Historical replay."""
from common import *
from probe import seek
import itertools,sys
from statistics import mean
sys.path.insert(0,str(D/'behavior'))
from intervention import add_controls,build,channel,overlap,features,tier,cohort,live

def check():
    for n in range(1,8):
        for bits in itertools.product([0,1],repeat=n):
            for fb in range(n):
                outcome=next((i for i,v in enumerate(bits) if v),fb)
                i,seen=seek(range(n),fb,bits.__getitem__)
                assert i==outcome and len(seen)<=n
                for cap in range(n):
                    a,chosen=seek(range(n),fb,bits.__getitem__,cap)
                    assert len(chosen)<=cap and (a==fb or bits[a])

def main():
    data=add_controls(build())
    obs=live.read('labels')
    rec=[]
    for panel,rows in data.items():
        allrows=[]
        for row in rows:
            t,sysname,qs,g=row
            original=channel(row)
            sc=overlap([set(features[t][q['h']]) for q in qs])
            ok='F' in g[-1][0] and '?' not in g[-1][0]
            arms={}
            for kind in ('ao','ptv','micro_ptv','jac','omit'):
                old=original['old_'+kind]
                order=sorted(range(len(qs)),key=lambda i:-sc[kind][i])
                def test(i):return tier(g[-1][i+1])==2
                for cap in (0,1,2,3,None):
                    for skip in (True,False):
                        i,calls=seek(order,old,test,cap,skip) if ok else (old,[])
                        if cap is None:assert i==original['gate_'+kind]
                        arms[kind,str(cap),skip]=(i,len(calls))
            allrows.append((t,sysname,arms,[int(obs[q['t']]) for q in qs],len(qs) if ok else 0))
        full=sum(n for *_,n in allrows)
        for (kind,cap,skip) in arms:
            by=defaultdict(list)
            totals=Counter()
            for t,system,z,y,n in allrows:
                i,q=z[kind,cap,skip]
                o=z[kind,'0',True][0]
                best=z[kind,'None',True][0]
                by[cohort[t]['repo'],t].append(y[i]-y[o])
                totals.update(correct=y[i],wins=y[i]>y[o],losses=y[i]<y[o],queries=q,flips=i!=best)
            delta=paired([(r,mean(vals)) for (r,t),vals in by.items()])
            rec.append(dict(panel=panel,method=kind,cap=cap,skip=int(skip),n=len(allrows),
                            full=full,**totals,**delta))
    save('sparse.csv',rec)

if __name__=='__main__':check();main()
