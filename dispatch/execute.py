"""Verify ordinary source hashes. Stream files as data to the locked-down worker."""
from base import *
import zipfile,subprocess as sp
def inputs(folder):
    prior=old()|{x['repo'].split('/')[-1] for x in table('longtail_lock.csv.gz')}
    paths=set();manifest=[]
    if (D/'libraries.gz').exists():entries=load('libraries.gz')
    else:entries=[json.loads(p.read_text()) for p in sorted(folder.glob('*.json'))]
    for r,w,url,h in entries:
        if r.startswith('sponsors/') or r.split('/')[-1] in prior or r in paths:continue
        paths.add(r);assert hashlib.sha256((folder/w).read_bytes()).hexdigest()==h
        manifest.append([r,w,url,h])
        with zipfile.ZipFile(folder/w) as z:
            for p in sorted(z.namelist()):
                if not p.endswith('.py') or re.search(r'(^|/)(test|bench|demo|example)',p) or z.getinfo(p).file_size>600000:continue
                b=z.read(p)
                if b'>>>' in b:yield json.dumps([r,p,b.decode('utf8','replace')])
    compact('libraries.gz',manifest)
def run(folder,mode):
    assert mode in ('predict','grade')
    cmd=('docker run --rm -i --network none --read-only --user 65534:65534 --cap-drop ALL '
         '--security-opt no-new-privileges --pids-limit 48 --memory 900m --cpus 1 '
         '--tmpfs /tmp:rw,nosuid,nodev,noexec,size=120m -e PYTHONDONTWRITEBYTECODE=1 '
         '-e PYTHONHASHSEED=0 -e HOME=/tmp --entrypoint python').split()
    payload='\n'.join(inputs(folder)).encode()
    print('Modules',payload.count(b'\n')+1,flush=True)
    result=sp.run(cmd+['-v',str(D/'worker.py')+':/worker.py:ro','patch-evidence19:final','/worker.py',mode],
            input=payload,stdout=sp.PIPE,check=True,timeout=1200)
    rows=[json.loads(line) for line in result.stdout.splitlines()]
    if mode=='predict':
        assert len(set(x[2] for x in rows))==len(rows)
        print('Repositories, functions, tasks',len(set(x[0] for x in rows)),len(set(x[1] for x in rows)),len(rows))
        print(Counter(x[0] for x in rows))
        compact('public.gz',rows)
    else:
        assert [(x[2],x[3]) for x in load('public.gz')]==[(x[0],x[1]) for x in rows]
        print(len(rows),sum(not x[3] for x in rows))
        compact('hidden.gz',rows)
if __name__=='__main__':run(Path(sys.argv[1]),sys.argv[2])
