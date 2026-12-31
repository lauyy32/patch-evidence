from serve import verify,reinvest
from stats24 import HERE
import json,gzip,csv


def check():
    pred={r['task']:r for r in csv.DictReader((HERE/'predictions.csv').open(encoding='utf8'))}
    caps={r['task']:r['ceilings'] for r in csv.DictReader((HERE/'ceilings.csv').open(encoding='utf8'))}
    used=0
    seen=set()
    for part in sorted((HERE/'inputs').glob('external*.gz')):
        for sp,repo,t,rows in map(json.loads,gzip.open(part)):
            p=pred[t]
            seen.add(t)
            sets=[set(x[2]) if x[1] else None for x in rows]
            provider=lambda i:rows[i+8][-1]
            def compare(name,w,n,qs):
                assert p[name]==str(w+8 if w>=0 else -1)+'/'+str(n)+'/'+'.'.join(str(i+8) for i in qs)
            w,qs=verify(sets[8:12],provider)
            compare('strong4_tier_omit',w,4,qs)
            assert len(set(caps[t]))==1
            cap=int(caps[t][0])
            v,steps=verify(sets[8:12],provider,(cap>=2,cap%2==1))
            assert w==v
            used+=len(steps)
            w,n,qs=reinvest(sets[8:12],[lambda i=i:sets[i] for i in range(4)],provider)
            compare('reinvest_exact',w,4+n,qs)
    assert len(seen)==979 and used==1737
    print(len(seen),'tasks aligned,',used,'ceiling queries')


if __name__=='__main__':
    check()
