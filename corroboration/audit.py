"""Check user-supplied archive, local inputs and outputs of an already completed run.
Reads files as bytes. Never executes code from an archive.
"""
from common import *
import sys,zipfile
def digest(b):return hashlib.sha256(b).hexdigest()
def verify(source,ran):
    assert digest(source.read_bytes())=='85ff02f38c3be41d294de204771a9a8058795a75d4bb614eee2f53a268a0a175'
    with zipfile.ZipFile(source) as z:
        folder='patch-evidence-round27-ao-mass-handoff/'
        def raw(p):return z.read(folder+p)
        def index(p):
            return dict((file,sha) for sha,file in (s.split(None,1) for s in raw(p).decode().splitlines() if s.strip()))
        allfiles=index('PACKAGE_SHA256SUMS.txt')
        inputs=index('data/DATA_SHA256SUMS.txt')
        assert len(allfiles)==72 and len(inputs)==39
        for path,h in allfiles.items():assert digest(raw(path))==h,path
        for path,h in inputs.items():
            _,area,name=path.split('/',2)
            actual=ROOT/area.split('_',1)[1]/name
            assert digest(actual.read_bytes())==h,path
        rows=[]
        for p,h in sorted(allfiles.items()):
            if p.startswith('results/') and p.endswith('.csv'):
                b=(ran/p).read_bytes()
                assert b==raw(p),p
                rows.append(dict(file=p,bytes=len(b),sha256=h))
        assert len(rows)==9
        save('original.csv',rows)
        print('Verified 72 checksums, 39 repository inputs, 9 identical CSVs.')
if __name__=='__main__':verify(*map(Path,sys.argv[1:]))
