"""Development replay on an already revealed issue. Run in the local replication directory."""
from join import *
from shape import examples,infer,probes
import tarfile,io,subprocess as sp,tempfile,zipfile
image='python@sha256:8ca9f9d0f4df2af674092e7e9d79ce7985e783cecfe070f8ea850801b6520bf7'
task='sympy__sympy-23262'
base='fdc707f73a65a429935c01532cd3970d3355eab6'
def collection():
 raw=Path('sympy-base.tar.gz').read_bytes()
 assert h(raw)=='8fcabc126d4e862f7d49ec61dbc45b955ea8af867a431a6d4a300f063cb83d80'
 files={}
 with tarfile.open(fileobj=io.BytesIO(raw)) as src:
  for f in src:
   if f.isfile() and f.name.startswith('sympy-'+base+'/sympy/') and f.name.endswith('.py'):
    name=f.name.split('/',1)[1]
    assert '..' not in name and '\\' not in name
    files[name]=src.extractfile(f).read()
 seeds=list(examples(files['sympy/utilities/tests/test_lambdify.py'].decode()))
 rules=[r for r in infer(seeds) if r['factory']=='lambdify' and r['argument']==1]
 Path('rules.json').write_text(json.dumps(dict(seeds=seeds,rules=rules),indent=1)+'\n',encoding='utf8')
 print(rules,flush=True)
 assert {r['kind'] for r in rules}=={'tuple','list'}
 cases=[[tree,m] for m in ['default','sympy'] for tree in probes(rules)]
 files['cases.json']=json.dumps(cases).encode()
 for name in ['shape.py','worker.py']:files[name]=Path(name).read_bytes()
 wheel=next(Path('wheels').glob('mpmath-*.whl'))
 with zipfile.ZipFile(wheel) as z:
  for name in z.namelist():
   if name.startswith('mpmath/') and name.endswith('.py') and '..' not in name:files[name]=z.read(name)
 return files,cases
def modify(files,patch):
 target=['sympy/printing/pycode.py','sympy/utilities/lambdify.py']
 with tempfile.TemporaryDirectory() as d:
  for n in target:
   p=Path(d,n);p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(files[n])
  args=['git','apply','--whitespace=nowarn']+['--include='+n for n in target]
  requested=[x[6:] for x in patch.splitlines() if x.startswith('+++ b/sympy/')]
  assert requested and set(requested)<=set(target),requested
  sp.run(args,cwd=d,input=patch.encode(),check=True)
  changed={n:Path(d,n).read_bytes() for n in target if Path(d,n).read_bytes()!=files[n]}
  assert set(changed)==set(requested)
  return {**files,**changed}
def execute(files,direction):
 stream=io.BytesIO()
 with tarfile.open(fileobj=stream,mode='w') as z:
  for n,b in files.items():
   f=tarfile.TarInfo(n);f.size=len(b);z.addfile(f,io.BytesIO(b))
 script='set -e; cd /tmp; mkdir worktree; cd worktree; tar xf -; python -B worker.py '+str(direction)
 args=['docker','run','--rm','--network','none','--read-only','--user','65534:65534','--cap-drop','ALL','--security-opt','no-new-privileges','--tmpfs','/tmp:rw,nosuid,nodev,size=300m','--memory','900m','--pids-limit','80','--cpus','2','-i','--entrypoint','sh',image,'-c',script]
 r=sp.run(args,input=stream.getvalue(),stdout=sp.PIPE,timeout=100,check=True)
 return json.loads(r.stdout)[::direction]
def main():
 files,cases=collection()
 gold=load(Path('review.json'))['LearnByInteract|'+task]['task']
 assert gold['base_commit']==base
 patches={'base':'','developer':gold['patch']}
 for t,folder in zip(systems,sorted((root/'tool_results').iterdir())):
  patches[t]=next(json.loads(l)['model_patch'] for l in (folder/'all_preds.jsonl').read_bytes().splitlines() if json.loads(l)['instance_id']==task)
  s=next(x for x in read('slots.csv') if x['task']==task and x['tool']==t)
  assert h(patches[t].encode())==s['patch'] and h(patches['developer'].encode())==s['gold']
 obs=[]
 for name,patch in patches.items():
  code=modify(files,patch) if patch else files
  for direction in (1,-1):
   out=execute(code,direction)
   assert len(out)==len(cases)
   print(name,direction,sum(y==['ok',q[0]] for q,y in zip(cases,out)),Counter(y[1] for y in out if y[0]=='exception'),flush=True)
   for i,((tree,mode),y) in enumerate(zip(cases,out)):
    obs.append(dict(arm=name,direction=direction,probe=i,backend=mode,tree=json.dumps(tree),answer=json.dumps(y),match=int(y==['ok',tree])))
 write('replay.csv',obs)
 write('environment.csv',[dict(file=str(p.as_posix()),sha256=h(p.read_bytes())) for p in [Path('sympy-base.tar.gz'),next(Path('wheels').glob('mpmath-*.whl')),Path('shape.py'),Path('worker.py'),Path('replay.py')]])
if __name__=='__main__':main()
