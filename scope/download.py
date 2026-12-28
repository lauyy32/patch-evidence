import urllib.request as u,json,hashlib,time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
repo='anonymous-swepatchtest/SWEPatchTest'
rev='9f9d2d8452067ef17b51506a3492072bb92ed8d2'
url=f'https://huggingface.co/datasets/{repo}/resolve/{rev}/data/swepatchtest_v2.jsonl'
N=5051421080
S=32*1024**2
def fetch(i):
 a=i*S;b=min(N,a+S)-1
 path=Path('chunks','%04d'%i)
 if path.is_file() and path.stat().st_size==b-a+1:return
 for j in range(5):
  try:
   r=u.urlopen(u.Request(url+'?download=true&part='+str(i),headers={'Range':f'bytes={a}-{b}'}),timeout=75)
   assert r.status==206 and r.headers['Content-Range'].startswith('bytes %d-'%a),(r.status,r.headers.get('Content-Range'))
   x=r.read();assert len(x)==b-a+1
   path.write_bytes(x);print(i,flush=True);return
  except Exception as e:print('retry',i,j,type(e).__name__,str(e)[:55],flush=True);time.sleep(j*2+1)
 raise RuntimeError(i)
if __name__=='__main__':
 Path('chunks').mkdir(exist_ok=True)
 meta=json.load(u.urlopen(f'https://huggingface.co/api/datasets/{repo}/tree/{rev}/data'))
 print(meta,flush=True)
 Path('source.json').write_text(json.dumps(meta))
 with ThreadPoolExecutor(7) as pool:list(pool.map(fetch,range((N+S-1)//S)))
 sha=hashlib.sha256()
 for f in sorted(Path('chunks').glob('*')):sha.update(f.read_bytes())
 print(sha.hexdigest())
 assert sha.hexdigest()==meta[0]['lfs']['oid']
