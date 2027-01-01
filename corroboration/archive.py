"""Ship compact task-local incidence for both family panels, no source patches."""
import sys,lzma
from common import *
def pack(folder):
    out=D/'family_data'
    out.mkdir(exist_ok=True)
    for split in ('dev','test'):
        for kind in ('x','y'):
            name=kind+'_'+split
            z=list(read(folder/(name+'.gz')))
            if kind=='x':
                for _,_,p in z:
                    for row in p:
                        a=row[-1]
                        row[-1]=[x-y for x,y in zip(a,[0]+a)]
            step=(12 if split=='dev' else 26) if kind=='x' else len(z)
            for i in range(0,len(z),step):
                raw=json.dumps(z[i:i+step],separators=(',',':')).encode()
                (out/(name+'_%03d.xz'%i)).write_bytes(lzma.compress(raw,preset=4))

def unpack(folder):
    folder.mkdir(parents=True,exist_ok=True)
    for split in ('dev','test'):
        for kind in ('x','y'):
            name=kind+'_'+split
            rows=[]
            for f in sorted((D/'family_data').glob(name+'_*.xz')):
                for row in json.loads(lzma.decompress(f.read_bytes())):
                    if kind=='x':
                        from itertools import accumulate
                        for v in row[-1]:v[-1]=list(accumulate(v[-1]))
                    rows.append(json.dumps(row,separators=(',',':')))
            f=folder/(name+'.gz')
            raw=('\n'.join(rows)+'\n').encode()
            print(name,len(rows),hashlib.sha256(raw).hexdigest())
            if f.exists():assert gzip.decompress(f.read_bytes())==raw
            else:f.write_bytes(gzip.compress(raw,mtime=0))

if __name__=='__main__':
    if '--pack' in sys.argv:pack(Path(sys.argv[1]))
    unpack(Path(sys.argv[1]))
