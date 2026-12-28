"""Keep completed snapshots. Handle debug text from two candidates without changing the inputs."""
from grids import *
import framed
if __name__=='__main__':
 files,meta=prep()
 assert {p:h(b) for p,b in files.items()}=={p:v for p,v in load(Path('grid.lock'))['hashes'].items() if p in files}
 def run(k):
  p=Path('gridrun',k+'.json')
  if p.exists() or k+'.py' not in files:return
  out=framed.drive(k,files)
  assert len(out[0])==len(out[1])==11
  p.write_bytes((json.dumps(out,sort_keys=True)+'\n').encode())
 with ThreadPoolExecutor(max_workers=3) as pool:list(pool.map(run,[m['arm'] for m in meta]))
 # Rejoin using the unchanged grade path.
 sys.argv=['grids.py','score']
 main()
