"""Join R24 featurize() records without loading a new outcome. Use optional source cache."""
from pools import pools
from common import *
import sys

def project(cache):
    need={t for s,r,t,p in pools() if s!='24'}
    out=defaultdict(lambda:defaultdict(list))
    for g in sorted(cache.glob('*-0*.gz')):
        for sp,r,t,b,src,key,i,ok,edit,x in read(g):
            if t in need:out[t][src].append((i,key,ok,edit,x))
    data=[]
    for s,r,t,p in pools():
        if s=='24':continue
        atoms={}
        xs=[]
        for src in ('combo2','iter2'):
            for i,key,ok,e,x in sorted(out[t][src])[:8]:
                slot=p[len(xs)]
                assert slot[0]==int(src=='combo2') and slot[1]==ok
                assert slot[2]=={atoms.setdefault(a,len(atoms)) for a in e},(t,i)
                xs.append(x)
        assert len(xs)==len(p)
        data.append(json.dumps([t,xs],separators=(',',':')))
    (D/'activity.gz').write_bytes(gzip.compress(('\n'.join(data)+'\n').encode(),mtime=0))

def load():
    z=dict(read(D/'activity.gz'))
    for f in sorted((ROOT/'prospect/inputs').glob('*.gz')):
        for s,r,t,p in read(f):
            assert t not in z
            z[t]=[v[3] for v in p[8:]+p[:8]]
    return z
if __name__=='__main__':project(Path(sys.argv[1]))
