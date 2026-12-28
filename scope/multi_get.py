import sys,json,hashlib,urllib.request as u,concurrent.futures as cf,time
from pathlib import Path as P
repo='3713713e3311d2de0f56337f54a37aa70d398b98'
hf='dd79647e74fd1db6297b636edbed3a528bf0ef05'
inputs=json.load(open('multi_sources.json'))
def fetch(task):
 k,url=task
 path=P('multi_raw')/k
 if path.exists():return
 for j in range(4):
  try:
   b=u.urlopen(url,timeout=80).read()
   if k.endswith('json'):assert hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==inputs[k]
   else:assert b[-4:]==b'PAR1'
   path.parent.mkdir(exist_ok=True,parents=True);path.write_bytes(b);return
  except Exception as e:print(k,type(e).__name__,str(e)[:55],flush=True);time.sleep(1+j)
 raise OSError(k)
if __name__=='__main__':
 what=sys.argv[1]
 items=[(k,'https://raw.githubusercontent.com/SWE-bench-Live/submission/'+repo+'/'+k) for k in inputs if k.endswith('/'+what+'.json')]
 if what=='preds':
  items.extend((k+'.parquet',f'https://huggingface.co/datasets/SWE-bench-Live/MultiLang/resolve/{hf}/data/{k}-00000-of-00001.parquet') for k in ('java','go','js','ts'))
 else:assert P('multi.lock').exists()
 with cf.ThreadPoolExecutor(6) as p:list(p.map(fetch,items))
 print(len(items))
