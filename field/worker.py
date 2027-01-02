"""Read-only mounts. Fresh tmpfs directory and new pytest process per check."""
import sys, os, json, re, hashlib, subprocess, tempfile, tarfile, time
from pathlib import Path

def run(x, tmp):
    with tarfile.open('/data/'+x['id']+'.tgz') as t:
        t.extractall(tmp,filter='data')
    root,=Path(tmp).iterdir()
    for path,src in x['changes'].items():
        f=root/path
        assert root in f.resolve().parents
        f.parent.mkdir(parents=True,exist_ok=True)
        f.write_bytes(src.encode())
    env=dict(os.environ,PYTHONPATH=f"{root}:{root}/src:/deps")
    cmd=[sys.executable,'-m','pytest','-q','--disable-warnings','--tb=short','-p','no:cacheprovider','-o','addopts=','-x','-p','pytest_asyncio.plugin','-p','pytest_mock.plugin','--',*x['tests']]
    t=time.perf_counter()
    try:
        p=subprocess.run(cmd,cwd=root,env=env,timeout=20,stdin=subprocess.DEVNULL,
                         stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
        out=p.stdout
        code=p.returncode
    except subprocess.TimeoutExpired:
        code,out=124,b''
    return dict(code=code,pytest=time.perf_counter()-t,log=hashlib.sha256(out).hexdigest(),
                counts=dict((k.decode(),int(n)) for n,k in re.findall(rb'(\d+) (passed|failed|skipped|error)',out[-300:])),
                missing=[m.decode() for m in re.findall(rb"No module named '([\w.]+)'",out)][:3])
print('ready',flush=True)
for line in sys.stdin:
    try:
        with tempfile.TemporaryDirectory() as tmp:
            row=run(json.loads(line),tmp)
    except Exception as exc:
        row=dict(code=125,error=type(exc).__name__)
    print(json.dumps(row),flush=True)
