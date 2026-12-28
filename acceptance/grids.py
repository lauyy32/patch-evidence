from run_grid import *
from extract import recover,apply
from concurrent.futures import ThreadPoolExecutor
lab=Path('../patch-lab')
def prep():
 files=prepare();files['grid_worker.py']=Path('grid_worker.py').read_bytes()
 meta=[]
 for p in sorted((lab/'raw').glob('*.jsonl')):
  v=[json.loads(s) for s in p.read_bytes().splitlines() if task.encode() in s and json.loads(s)['instance_id']==task]
  assert len(v)<=1
  patch=v[0]['model_patch'] or '' if v else ''
  state='missing' if not v else 'empty' if not patch.strip() else 'pending'
  if state=='pending':
   for method in ['original','linebreak','recount']:
    mod=patch
    if method!='original':
     marker=' b/'+path+'--- a/'
     mod=mod.replace(marker,marker.replace('---','\n---')).rstrip('\n')+'\n'
    with tempfile.TemporaryDirectory() as d:
     q=Path(d,path);q.parent.mkdir(parents=True);q.write_bytes(files['base.py'])
     cmd=['git','apply','--whitespace=nowarn','--include='+path]
     if method=='recount':cmd+=['--recount']
     if sp.run(cmd,input=mod.encode(),cwd=d,stderr=sp.PIPE).returncode==0 and q.read_bytes()!=files['base.py']:
      files[p.stem+'.py']=q.read_bytes();state=method;break
  meta.append(dict(arm=p.stem,patch=h(patch.encode()) if patch else '',method=state))
 return files,meta
def summary(z,rules,res):
 f=next(r for r in rules if r['prop']=='l1_ratio_')
 def eq(a,b):return len(a)==len(b)>0 and all(x is not None and y is not None and isclose(x,y,abs_tol=1e-10) for x,y in zip(a,b))
 def valid(v):return 'scores' in v and apply(f,{'refit':False},v['grid'],v['scores'],v.get('obs')) is True
 def same(x,y):
  if 'error' in x or 'error' in y:return x.get('error')==y.get('error')
  return eq(x['obs'],y['obs'])
 lab={r['arm']:r['resolved'] for r in res}
 gold=z['developer'][0]
 assert all(valid(gold[i]) for i in [2,4,6,8,10])
 out=[]
 for name,(a,b) in sorted(z.items()):
  assert a==b and len(a)==11
  # Test labels from disjoint data seeds, different grid, developer's working array API.
  n=sum(same(a[i],gold[i+1]) for i in [3,5,7,9])
  doc=apply(f,{'refit':False},a[0]['grid'],a[0]['scores'],a[0].get('obs')) if 'scores' in a[0] else False
  out.append(dict(arm=name,resolved=lab.get(name,'dev'),passHidden=n,target=int(n==4),none=1,
    strict=int(same(a[0],gold[0])),skip=int('error' in gold[0] or same(a[0],gold[0])),
    crash=int('error' not in a[0]),rule='?' if doc=='?' else int(doc),
    viaArray=int(same(a[0],gold[2])),reverse=int('error' not in a[0] and same(a[0],a[1])),
    ownArray=int('error' not in a[0] and same(a[0],a[2])),ruleTwo=int(valid(a[0]) and valid(a[1]))))
 return out
def main():
 files,meta=prep()
 rules=recover(files['base.py'].decode())
 lock={p:h(b) for p,b in files.items()}
 lock.update({p:h(Path(p).read_bytes()) for p in ['grids.py','run_grid.py','extract.py','fold.py','GRID.md']})
 if sys.argv[1]=='lock':
  write('grid_cohort.csv',meta)
  print(Counter(r['method'] for r in meta))
  Path('grid.lock').write_bytes((json.dumps(dict(hashes=lock,contract=rules,cohort=h(Path('grid_cohort.csv').read_bytes())),sort_keys=True)+'\n').encode());return
 assert load(Path('grid.lock'))==dict(hashes=lock,contract=rules,cohort=h(Path('grid_cohort.csv').read_bytes()))
 assert read('grid_cohort.csv')==meta
 names=['base','developer',*systems]+[r['arm'] for r in meta if r['arm']+'.py' in files]
 def execute(k):
  v=drive(k,files)
  Path('gridrun',k+'.json').write_bytes((json.dumps(v,sort_keys=True)+'\n').encode())
  print(k,'stable',v[0]==v[1],flush=True)
 if sys.argv[1]=='run':
  Path('gridrun').mkdir(exist_ok=True)
  with ThreadPoolExecutor(max_workers=3) as pool:list(pool.map(execute,names))
 z={k:load(Path('gridrun',k+'.json')) for k in names}
 Path('gridruns.json').write_bytes((json.dumps(z,sort_keys=True,separators=(',',':'))+'\n').encode())
 res=[dict(arm=p.stem,resolved=int(task in load(p)['resolved'])) for p in sorted((lab/'results').glob('*.json'))]
 write('grid_labels.csv',res)
 write('grid_decisions.csv',summary(z,rules,res))
if __name__=='__main__':main()
