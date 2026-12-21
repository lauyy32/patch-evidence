"""Acquire public inputs. Outcome downloads are a separate command after locking."""
import sys, json, re, hashlib, concurrent.futures as cf, urllib.request as net
from pathlib import Path
R=Path(__file__).resolve().parent
L=R.parent/'patch-lab'
def read(p):return json.loads(p.read_text(encoding='utf8'))
def save(p,obj):
 p.parent.mkdir(parents=True,exist_ok=True)
 p.write_text(json.dumps(obj,sort_keys=True,ensure_ascii=False,indent=1)+'\n',encoding='utf8')
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(p):return sha(p.read_bytes())
rev='40f164d5b8f1d249bf95a6df8b74b577fd8e519d'
models=read(R/'panel.json')
def get(t):
 url,p=t
 if p.is_file():return True
 for n in range(3):
  try:
   with net.urlopen(url,timeout=35) as s:
    v=s.read(32000001)
    assert 0<len(v)<=32000000
    if s.headers.get('Content-Length'):assert len(v)==int(s.headers['Content-Length'])
    if p.suffix=='.jsonl':
     for line in v.split(b'\n'):
      if line.strip():assert 'instance_id' in json.loads(line)
    if p.suffix=='.json':json.loads(v)
    if p.suffix=='.parquet':assert v[:4]==v[-4:]==b'PAR1'
   p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(v);return True
  except Exception as e:err=str(e)
 print(p.name,err[:60]);return False
def download(jobs):
 with cf.ThreadPoolExecutor(8) as ex:print('downloaded',sum(ex.map(get,jobs)),'of',len(jobs),flush=True)
def inputs():
 import duckdb
 jobs=[('https://huggingface.co/datasets/SWE-bench/SWE-bench_'+s+'/resolve/'+k+'/data/test-00000-of-00001.parquet',L/(s+'.parquet')) for s,k in [('Lite','b0dde1093fe417d83b7184254edf8199c1f0dff5'),('Verified','78f471bf655a3137b2e8a75af1501690ec009ec3')]]
 jobs += [('https://swe-bench-submissions.s3.amazonaws.com/lite/'+m+'/all_preds.jsonl',L/'raw'/(m+'.jsonl')) for m in models]
 download(jobs)
 db=duckdb.connect()
 old={t[0] for t in db.execute('select instance_id from read_parquet(?)',[str(L/'Verified.parquet')]).fetchall()}
 data={i:dict(repo=r,base=b,issue=q,patches={}) for i,r,b,q in db.execute('select instance_id,repo,base_commit,problem_statement from read_parquet(?)',[str(L/'Lite.parquet')]).fetchall()}
 assert len(old)==500 and len(data)==300
 calibration=sorted(old&set(data))
 save(L/'calibration.json',calibration)
 data={i:t for i,t in data.items() if i not in old}
 print('overlap / held out',len(calibration),len(data))
 mapping={i:{} for i in data}
 for m in models:
  p=L/'raw'/(m+'.jsonl')
  if not p.exists():continue
  for l in p.read_bytes().split(b'\n'):
   if not l.strip():continue
   q=json.loads(l);i=q['instance_id'];diff=q.get('model_patch') or ''
   if i not in data or not diff:continue
   paths=set()
   for f in re.findall(r'^\+\+\+ (?:b/)?([a-zA-Z0-9_./-]+\.py)\s*$',diff,re.M):
    if not re.fullmatch(r'[\w.-]+(?:/[\w.-]+)*',f) or '..' in f or re.search(r'(^|/)(tests?(/|_)|testing/|docs?/|examples?/)|_test\.py$',f):continue
    if f.startswith(('src/','lib/','sympy/','django/','sklearn/','sphinx/','astropy/','requests/','pylint/','xarray/','mpl_toolkits/','_pytest/','seaborn/','flask/')):paths.add(f)
   if len(paths)!=1:continue
   key=sha(diff.encode());mapping[i].setdefault(key,[]).append(m)
   data[i]['patches'][key]=dict(file=next(iter(paths)),diff=diff)
 jobs=[]
 for i,v in data.items():
  assert re.fullmatch(r'[\w.-]+/[\w.-]+',v['repo']) and re.fullmatch('[a-f0-9]{40}',v['base']) and re.fullmatch(r'[\w-]+',i)
  from collections import Counter
  for path,n in Counter(t['file'] for t in v['patches'].values()).items():
   if n>=2:jobs.append(('https://raw.githubusercontent.com/'+v['repo']+'/'+v['base']+'/'+path,L/'base'/i/path))
 save(L/'inputs.json',data);save(L/'identity.json',mapping)
 print('source files',len(jobs),flush=True)
 download(jobs)
def outcomes():
 from freeze import verify
 verify()
 download([('https://raw.githubusercontent.com/SWE-bench/experiments/'+rev+'/evaluation/lite/'+m+'/results/results.json',L/'results'/(m+'.json')) for m in models if (L/'raw'/(m+'.jsonl')).exists()])
if __name__=='__main__':
 {'inputs':inputs,'outcomes':outcomes}[sys.argv[1]]()
