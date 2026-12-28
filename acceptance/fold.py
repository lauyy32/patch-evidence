"""Independent check of a contract explicitly stated before the upstream fix."""
from join import *
import tempfile,tarfile,io,subprocess as sp
from statistics import mean
from math import isclose
image='python@sha256:b53f496ca43e5af6994f8e316cf03af31050bf7944e0e4a308ad86c001cf028b'
task='scikit-learn__scikit-learn-14087'
path='sklearn/linear_model/logistic.py'
def prepare():
 sys.path.insert(0,'deps')
 import pyarrow.ipc as ipc
 q=next(r for r in ipc.open_stream(str(next(root.rglob('*.arrow')))).read_all().to_pylist() if r['instance_id']==task)
 assert q['base_commit']=='a5743ed36fbd3fbc8e351bdab16561fbfca7dfa1'
 orig=Path('logistic.py').read_bytes()
 assert sp.check_output(['git','hash-object','logistic.py']).strip()==b'1999f1dae7ba35e1e4fbde6d1175647b3aacb4b9'
 patches={'base':'','developer':q['patch']}
 for name,d in zip(systems,sorted((root/'tool_results').iterdir())):
  p=next(json.loads(l)['model_patch'] for l in (d/'all_preds.jsonl').read_bytes().splitlines() if json.loads(l)['instance_id']==task)
  slot=next(x for x in read('slots.csv') if x['task']==task and x['tool']==name)
  assert h(p.encode())==slot['patch'] and h(q['patch'].encode())==slot['gold']
  patches[name]=p
 files={p.as_posix():p.read_bytes() for p in [*Path('legacy').glob('*.whl'),Path('fold_worker.py')]}
 for name,patch in patches.items():
  with tempfile.TemporaryDirectory() as d:
   p=Path(d,path);p.parent.mkdir(parents=True);p.write_bytes(orig)
   if patch:sp.run(['git','apply','--include='+path],input=patch.encode(),cwd=d,check=True)
   files[name+'.py']=p.read_bytes()
 return files
def run():
 files=prepare()
 assert {p:h(b) for p,b in files.items()}==load(Path('fold.lock'))
 results={}
 for arm in ['base','developer',*systems]:
  buf=io.BytesIO()
  with tarfile.open(fileobj=buf,mode='w') as t:
   for p,b in files.items():
    if p not in ['fold_worker.py',arm+'.py'] and not p.endswith('.whl'):continue
    f=tarfile.TarInfo(p if p!=arm+'.py' else 'module');f.size=len(b);t.addfile(f,io.BytesIO(b))
  script='set -e; cd /tmp; tar xf -; python -m pip install --no-cache-dir --no-index -t /libdeps/p legacy/*.whl >&2; cp module /libdeps/p/sklearn/linear_model/logistic.py; export PYTHONPATH=/libdeps/p OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1; python -B fold_worker.py 1; python -B fold_worker.py -1'
  args=['docker','run','--rm','--network','none','--read-only','--cap-drop','ALL','--security-opt','no-new-privileges','--user','65534:65534','--memory','1600m','--cpus','2','--pids-limit','90','--tmpfs','/tmp:rw,nosuid,nodev,size=700m','--tmpfs','/libdeps:rw,exec,nosuid,nodev,size=450m,mode=1777','-i','--entrypoint','sh',image,'-c',script]
  with open(arm+'.log','wb') as err:
   a,b=sp.run(args,input=buf.getvalue(),stderr=err,stdout=sp.PIPE,timeout=150,check=True).stdout.splitlines()
  results[arm]=[json.loads(a),json.loads(b)[::-1]]
  print(arm,results[arm][0]==results[arm][1],Counter(v.get('error','returned') for v in results[arm][0]),flush=True)
 Path('folds.json').write_bytes((json.dumps(results,sort_keys=True)+'\n').encode())
def qualify(x):
 if 'error' in x:return 'exception'
 scores=x['scores'];grid=x['grid']
 assert len(scores)==3 and all(len(v)==len(grid) for v in scores)
 if any(v.count(max(v))!=1 for v in scores):return 'tie'
 desired=mean(grid[v.index(max(v))] for v in scores)
 return 'ok' if x['obs'] and all(isclose(value,desired,abs_tol=1e-10) for value in x['obs']) else 'wrong'
def report(data):
 rows=[]
 for k,(a,b) in data.items():
  assert a==b and len(a)==12
  cnt=Counter(map(qualify,a))
  rows.append(dict(arm=k,ok=cnt['ok'],wrong=cnt['wrong'],error=cnt['exception'],ties=cnt['tie']))
 return rows
if __name__=='__main__':
 if sys.argv[1]=='lock':Path('fold.lock').write_bytes((json.dumps({p:h(b) for p,b in prepare().items()},sort_keys=True)+'\n').encode())
 else:run();write('fold_summary.csv',report(load(Path('folds.json'))))
