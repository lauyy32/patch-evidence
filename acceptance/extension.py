from replay import *
from concurrent.futures import ThreadPoolExecutor
from threading import Lock
lab=Path('../patch-lab')
def patches():
 yield 'base',''
 yield 'developer',load(Path('review.json'))['LearnByInteract|'+task]['task']['patch']
 for t,d in zip(systems,sorted((root/'tool_results').iterdir())):
  yield t,next(json.loads(l)['model_patch'] for l in (d/'all_preds.jsonl').read_bytes().splitlines() if json.loads(l)['instance_id']==task)
 for p in sorted((lab/'raw').glob('*.jsonl')):
  items=[json.loads(l) for l in p.read_bytes().splitlines() if task.encode() in l and json.loads(l)['instance_id']==task]
  assert len(items)==1
  yield p.stem,items[0]['model_patch'] or ''
def prepare():
 manifest=[dict(arm=k,patch=h(v.encode()) if v else '') for k,v in patches()]
 write('cohort.csv',manifest)
 assert len(manifest)==22
 locked={p:h(Path(p).read_bytes()) for p in ['cohort.csv','shape.py','replay.py','validate_worker.py','extension.py','EXTENSION.md','rules.json','environment.csv']}
 Path('extension.lock').write_text(json.dumps(locked,sort_keys=True,indent=1)+'\n',encoding='utf8')
def apply(files,patch):
 # Only existing library modules are necessary. No tests or standalone scripts from patches run.
 targets=[s[6:] for s in patch.splitlines() if s.startswith('+++ b/sympy/') and '/tests/' not in s]
 assert targets and all(n in files and n.endswith('.py') for n in targets)
 with tempfile.TemporaryDirectory() as d:
  for n in targets:
   p=Path(d,n);p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(files[n])
  sp.run(['git','apply','--whitespace=nowarn']+['--include='+n for n in targets],cwd=d,input=patch.encode(),check=True)
  return {**files,**{n:Path(d,n).read_bytes() for n in targets}}
def replay_all():
 files,_=collection()
 files['worker.py']=Path('validate_worker.py').read_bytes()
 for p,b in load(Path('extension.lock')).items():assert h(Path(p).read_bytes())==b,p
 cohort=read('cohort.csv')
 assert cohort==[dict(arm=k,patch=h(v.encode()) if v else '') for k,v in patches()]
 def run(kv):
  k,v=kv
  if not v and k!='base':return k,{'status':'empty'}
  try:code=apply(files,v) if v else files
  except (AssertionError,sp.CalledProcessError):return k,{'status':'apply'}
  try:
   answers=[]
   for order in [1,-1]:
    answers.append(execute(code,order)[0])
   print(k,'stable',answers[0]==answers[1],flush=True)
   return k,dict(status='ok' if answers[0]==answers[1] else 'unstable',out=answers)
  except (sp.SubprocessError,ValueError):return k,{'status':'execution'}
 with ThreadPoolExecutor(max_workers=3) as pool:
  obj=dict(pool.map(run,patches()))
 Path('extended.json').write_text(json.dumps(obj,sort_keys=True,separators=(',',':'))+'\n',encoding='utf8')
def reveal():
 assert Path('extended.json').exists()
 write('results.csv',[dict(arm=p.stem,resolved=int(task in load(p)['resolved']),filehash=h(p.read_bytes())) for p in sorted((lab/'results').glob('*.json'))])
if __name__=='__main__':
 {'prepare':prepare,'run':replay_all,'reveal':reveal}[sys.argv[1]]()
