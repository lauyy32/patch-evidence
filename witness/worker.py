"""Linux container only. Run two orders in fresh interpreters. No label or host access."""
import ast, collections, hashlib, json, os, re, subprocess, sys, tarfile, warnings
from pathlib import Path as P
ROOT=P('/tmp/repo')
def safe(name):
    return name and not name.startswith('/') and '\\' not in name and '..' not in name.split('/') and '\x00' not in name
def base():
    ROOT.mkdir()
    with tarfile.open('/input.tgz','r|gz') as f:
        for m in f:
            if not m.isfile() or '/' not in m.name:continue
            rel=m.name.split('/',1)[1]
            if not safe(rel) or m.size>3500000:continue
            if re.search(r'\.(png|jpg|gif|pdf|zip|gz|whl|woff|mp4|mov|parquet|npy)$',rel,re.I):continue
            p=ROOT/rel
            p.parent.mkdir(exist_ok=True,parents=True)
            p.write_bytes(f.extractfile(m).read())
def apply(patch):
    files={}; changes={}
    for part in re.split(r'(?m)^diff --git ',patch.replace('\r\n','\n')):
        head=re.search(r'(?m)^--- (?:a/([^\n\t]+)|/dev/null)\s*\n\+\+\+ (?:b/([^\n\t]+)|/dev/null)\s*$',part)
        if not head:continue
        before,after=head.groups()
        path=after or before
        if not safe(path):raise ValueError('path')
        if not path.endswith('.py') or re.search(r'(^|/)(tests?|test_[^/]*)/',path) or P(path).name.startswith('test_'):continue
        if before and after and before!=after:raise ValueError('rename')
        src=ROOT/path
        if not before and src.exists():raise ValueError('exists')
        old=src.read_bytes().decode().replace('\r\n','\n').splitlines(keepends=True) if before else []
        lines=[];pos=0;hit=set()
        chunks=re.split(r'(?m)^@@ -(\d+)(?:,(\d+))? \+\d+(?:,\d+)? @@[^\n]*\n',part)
        if len(chunks)<4:raise ValueError('no hunk')
        for i in range(1,len(chunks),3):
            n,count,body=chunks[i:i+3]
            start=int(n)-(count!='0')
            if start<pos or start>len(old):raise ValueError('offset')
            lines+=old[pos:start];pos=start
            for line in body.splitlines(keepends=True):
                if not line or line[0] not in '+- ':continue
                if line[0] in ' -':
                    if pos>=len(old) or old[pos].rstrip('\n')!=line[1:].rstrip('\n'):raise ValueError('context')
                    pos+=1
                if line[0]=='+':hit.add(len(lines)+1)
                if line[0] in ' +':lines.append(line[1:])
            if pos!=start+int(count or 1):raise ValueError('count')
        files[path]=''.join(lines+old[pos:]) if after else None
        changes[path]=sorted(hit)
    if not files:raise ValueError('no production Python')
    return files,changes
def child():
    obj=json.load(sys.stdin)
    os.chdir(ROOT)
    sys.path[:0]=[str(ROOT/p) for p in ('src','.','lib','python','lib/spack','lib/spack/external') if (ROOT/p).is_dir()]
    ns={'__name__':'card','__file__':'<card>'}
    exec(compile(obj['card'],'<card>','exec'),ns)
    mon=sys.monitoring
    mon.use_tool_id(3,'evidence')
    delta=obj['lines']
    def monitor(code,line):
        fn=code.co_filename
        if fn.startswith('/tmp/repo/'):
            path=fn[10:]
            if path in delta and line in delta[path]:hits.add((path,line))
            if code.co_name!='<module>':calls.add(path)
        else:
            return mon.DISABLE
    mon.register_callback(3,mon.events.LINE,monitor)
    mon.set_events(3,mon.events.LINE)
    cases=ns['CASES']
    out=[None]*len(cases)
    encode=lambda o:json.dumps(o,sort_keys=True,allow_nan=False,ensure_ascii=True,separators=(',',':'))
    for j in (reversed(range(len(cases))) if obj['reverse'] else range(len(cases))):
        hits=set();calls=set()
        try:
            got,want=ns['probe'](cases[j])
            a,b=encode(got),encode(want)
            if len(a)+len(b)>8000:raise ValueError('oversize')
            status='P' if a==b else 'F'
            out[j]=[status,a,b,len(hits),len(calls)]
        except BaseException as e:
            out[j]=['?',type(e).__name__,str(e)[:180],len(hits),len(calls)]
    mon.set_events(3,0)
    print('\n__OBS19__'+encode(out))
def trial(card,lines,reverse):
    try:
        z=subprocess.run([sys.executable,'-B','/worker.py','child'],input=json.dumps(dict(card=card,lines=lines,reverse=reverse)).encode(),capture_output=True,timeout=15)
        if z.returncode or b'__OBS19__' not in z.stdout:return dict(error='process '+str(z.returncode),debug=z.stderr[-180:].decode(errors='ignore'))
        return json.loads(z.stdout.rsplit(b'__OBS19__',1)[1].splitlines()[0])
    except subprocess.TimeoutExpired:return dict(error='timeout')
    except Exception as e:return dict(error='decode '+type(e).__name__)
def run():
    task=json.load(sys.stdin)
    base()
    for key,patch in task['patches'].items():
        saved={}
        try:
            files,lines=apply(patch) if key!='base' else ({},{})
            for rel,src in files.items():
                path=ROOT/rel
                saved[path]=path.read_bytes() if path.exists() else None
                if src is None:path.unlink()
                else:
                    path.parent.mkdir(parents=True,exist_ok=True)
                    path.write_bytes(src.encode())
            res=[trial(task['card'],lines,b) for b in [False,True]]
        except Exception as e:
            res={'error':type(e).__name__+':'+str(e)[:160]}
        finally:
            for p,v in saved.items():
                if v is None:p.unlink(missing_ok=True)
                else:p.write_bytes(v)
        print(json.dumps([key,res]),flush=True)
if __name__=='__main__':
    if len(sys.argv)>1:child()
    else:run()
