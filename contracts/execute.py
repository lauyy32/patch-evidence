from pathlib import Path
import json,io,tarfile,subprocess,sys,concurrent.futures,hashlib
from install import repos
root=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def save(p,z):Path(p).write_bytes((json.dumps(z,ensure_ascii=True,allow_nan=False,separators=(',',':'))+'\n').encode())
def read(p):return json.loads(Path(p).read_bytes())
def pack(files):
 b=io.BytesIO()
 with tarfile.open(fileobj=b,mode='w') as t:
  for k,v in files.items():
   if isinstance(v,Path):
    t.add(v,arcname=k,filter=lambda e:e if e.isfile() or e.isdir() else None)
   else:
    h=tarfile.TarInfo(k);h.size=len(v);t.addfile(h,io.BytesIO(v))
 return b.getvalue()
node='node@sha256:83d923b3c7447fd998cbada9d918d67f64efc7375a104f4ce681f0e8cd496400'
py='python@sha256:df5f432ededef71dda688441d1e57f631b2427541ac6cce5cf65da41745d3f76'
def isolated(image,files,cmd,log):
 args=['docker','run','--rm','--network','none','--read-only','--cap-drop','ALL','--security-opt','no-new-privileges','--user','65534:65534','--memory','1200m','--cpus','2','--pids-limit','90','--tmpfs','/tmp:rw,nosuid,nodev,size=330m','-i','--entrypoint','sh',image,'-c','set -e; cd /tmp; tar xf -; '+cmd]
 with Path(log).open('wb') as f:
  return subprocess.run(args,stderr=f,input=pack(files),stdout=subprocess.PIPE,timeout=300,check=True).stdout.decode()
def families():
 return [(n,n.replace('/','_')+'-'+v) for n,vs in repos.items() for v in vs]
def run(z):
 n,key=z
 if phase=='smoke':
  tests=[[{'type':'integer'},2],[{'type':'integer'},'w'],[{'maxLength':2},'a'],[{'maxLength':2},'abc'],[{'allOf':[{'type':'boolean'}]},False]]
 else:tests=read('inputs.json')
 for order in (['forward'] if phase=='smoke' else ['forward','reverse']):
  fn=Path(phase)/(key+'-'+order)
  if fn.with_suffix(fn.suffix+'.txt').exists():continue
  try:
   data=isolated(node,{'node_modules':Path('modules')/key/'node_modules','adapter.mjs':Path('adapter.mjs'),'inputs.json':json.dumps(tests).encode()},'node adapter.mjs '+n+' '+order,str(fn)+'.log')
   v=data.split('OUTPUT ')[-1].strip();assert len(v)==len(tests) and set(v)<=set('01?')
   if phase=='smoke':assert v=='10101',v
   Path(str(fn)+'.txt').write_bytes((v+'\n').encode());print('OK',key,order,v.count('?'),flush=True)
  except Exception as e:print('FAILED',key,str(e)[:60],flush=True)
if __name__=='__main__':
 phase=sys.argv[1];assert phase in ['smoke','blind']
 if phase=='blind':
  from freeze import check
  check('design')
 Path(phase).mkdir(exist_ok=True)
 with concurrent.futures.ThreadPoolExecutor(3) as pool:list(pool.map(run,families()))
