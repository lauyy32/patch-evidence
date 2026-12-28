"""Join the released SWE-bench decisions without running any candidate code."""
import csv,json,hashlib,sys
from pathlib import Path
from collections import Counter
root=Path('PatchDiff/data')
db=Path('release/PatchDiff/results')
systems=['OpenHands','CodeStory','LearnByInteract']
def read(p):
 with Path(p).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def write(p,a):
 with open(p,'w',encoding='utf-8',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(a[0]),lineterminator='\n');w.writeheader();w.writerows(a)
def h(b):return hashlib.sha256(b).hexdigest()
def load(p):return json.loads(p.read_bytes())
def build():
 sys.path.insert(0,'deps')
 import pyarrow.ipc as ipc
 with ipc.open_stream(str(next(root.rglob('*.arrow')))) as src:
  tasks={r['instance_id']:r for r in src.read_all().to_pylist()}
 assert len(tasks)==500
 label={(r['tool'],r['instance_id']):r['correctness'] for r in read(db/'RQ34.csv')}
 assert len(label)==len(read(db/'RQ34.csv'))
 out=[];trace=[];files=[];audit={}
 for tool,folder in zip(systems,sorted((root/'tool_results').iterdir())):
  assert tool.lower() in folder.name.lower().replace('_','')
  preds=[json.loads(l) for l in (folder/'all_preds.jsonl').read_bytes().splitlines() if l.strip()]
  patches={r['instance_id']:r['model_patch'] for r in preds}
  assert len(preds)==len(patches)
  resolved=load(folder/'results.json')['resolved']
  assert len(set(resolved))==len(resolved)
  reg=load(db/('RQ1_'+tool+'_runall.json'))
  assert set(reg)<=set(resolved)
  scores={}
  for variant in ['difftests','qwen100','deepseek100']:
   runs=load(db/('RQ2_'+tool+'_'+variant+'.json'))
   print(tool,variant,len(runs),'outside resolved',len(set(runs)-set(resolved)))
   z={}
   for task,suite in runs.items():
    hits=[r for r in suite if r['differential_tests']]
    z[task]=(len(suite),len(hits),len({h(x['gen_test_file'].encode()) for x in hits}),sum(len(x['differential_tests']) for x in hits))
    if (tool,task) in label and variant=='difftests':
     audit[tool,task]=dict(task=tasks[task],patch=patches[task],hits=hits)
    if variant=='difftests':
     for i,q in enumerate(suite):
      if not q['differential_tests']:continue
      trace.append(dict(tool=tool,task=task,index=i,source=h(q['gen_test_file'].encode())[:20],n=len(q['differential_tests']),paired=int(bool(q.get('oracle_output') and q.get('model_output')))))
   scores[variant]=z
   del runs
  for t in sorted(resolved):
   assert t in patches
   v=reg.get(t,{})
   row=dict(tool=tool,task=t,project=tasks[t]['repo'],patch=h(patches[t].encode()),gold=h(tasks[t]['patch'].encode()),reg=v.get('difference','none'),failed=len(v.get('oracle_pass_model_fail',[])))
   if not patches[t].strip():row['patch']=''
   for k,s in scores.items():
    for suffix,n in zip(['','Hits','Unique','Tests'],s.get(t,(-1,)*4)):row[k+suffix]=n
   row['label']=label.get((tool,t),'unreviewed');out.append(row)
  files.extend([folder/'all_preds.jsonl',folder/'results.json'])
 assert set(label)<={(r['tool'],r['task']) for r in out}
 files.extend([next(root.rglob('*.arrow')),*sorted(db.glob('RQ*'))])
 write('sources.csv',[dict(file=f.as_posix(),sha256=h(f.read_bytes())) for f in files])
 write('slots.csv',out);write('trace.csv',trace)
 # Private inspection copy kept outside the public repository.
 Path('review.json').write_text(json.dumps({k[0]+'|'+k[1]:v for k,v in audit.items()}),encoding='utf8')
 print('slots',len(out),'hit rows',len(trace),'review',len(audit))
if __name__=='__main__':build()
