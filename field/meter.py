import json,time,hashlib,subprocess
from pathlib import Path
clock=time.perf_counter
here=Path(__file__).resolve().parent
def sha(b):
    return hashlib.sha256(b if isinstance(b,bytes) else b.encode()).hexdigest()
def save(p,x):
    Path(p).write_bytes((json.dumps(x,separators=(',',':'))+'\n').encode())
def load(p):
    return json.loads(Path(p).read_bytes())
def append(p,x):
    with open(p,'ab') as f:f.write((json.dumps(x,separators=(',',':'))+'\n').encode())
def rows(p):
    return [json.loads(line) for line in Path(p).read_bytes().splitlines()] if Path(p).exists() else []
class Box:
    def __init__(self):
        start=clock()
        cmd='docker run --rm -i --network none --read-only --user 65534:65534 --cap-drop ALL --security-opt no-new-privileges --pids-limit 64 --memory 1g --cpus 1 --tmpfs /tmp:rw,nosuid,nodev,noexec,size=384m -e PYTHONDONTWRITEBYTECODE=1 -e PYTHONHASHSEED=0 -e HOME=/tmp -e PYTEST_DISABLE_PLUGIN_AUTOLOAD=1'.split()
        for src,dst in [(Path('src').resolve(),'data'),(here/'worker.py','worker.py'),(Path('deps').resolve(),'deps')]:
            cmd+=['-v',src.as_posix()+':/'+dst+':ro']
        self.p=subprocess.Popen(cmd+['--entrypoint','python','patch-evidence19:final','/worker.py'],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
        assert self.p.stdout.readline().strip()==b'ready'
        self.boot=clock()-start
    def check(self,ident,tests,changes):
        start=clock()
        attempts=[]
        for i in range(2):
            self.p.stdin.write((json.dumps(dict(id=ident,tests=tests,changes=changes))+'\n').encode())
            self.p.stdin.flush()
            z=json.loads(self.p.stdout.readline())
            attempts.append(z)
            if z['code'] not in (124,125) and z['code']>=0:break
        return dict(seconds=clock()-start,attempts=attempts,code=z['code'])
    def close(self):
        self.p.stdin.close()
        assert self.p.wait(timeout=30)==0
