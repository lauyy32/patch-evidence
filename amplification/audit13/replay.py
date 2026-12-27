"""Replay in a sandbox containing no raw labels, repository clones or previously scored outputs."""
import zipfile,subprocess as sp,hashlib,json,sys,os
from pathlib import Path
H=Path(__file__).resolve().parent;root=H.parent;out=H/'offline';out.mkdir(exist_ok=True)
def sha(v):return hashlib.sha256(v).hexdigest()
def load(p):return json.loads(p.read_bytes())
def run():
 files={}
 with zipfile.ZipFile(root.parent/'behavior-amplification-replay.zip') as arc:
  assert arc.testzip() is None
  for f in ['protocol.lock','prediction.lock']:
   d=load(root/f)
   assert arc.read(f)==(root/f).read_bytes()
   for n,h in d.items():
    buf=arc.read(n)
    assert sha(buf)==h==sha((root/n).read_bytes()),n
    if n.startswith('results/') or n in ['score.py','protocol.lock','data/bank.json','data/vault.json']:continue
    path=out/n
    assert path.resolve().is_relative_to(out.resolve())
    path.parent.mkdir(exist_ok=True,parents=True);path.write_bytes(buf)
   files[f]=len(d)
 assert not (out/'results'/'labels.json').exists() and not (out/'patch_correctness').exists()
 for name in ['evidence.py','selectbank.py','predict.py']:
  sp.run([sys.executable,name],cwd=out,check=True,env=dict(os.environ,PYTHONHASHSEED='693'))
 for n in ['bank.json','predictions.csv','random.csv','orders.json','development.csv','design.csv','control-qc.json','blind-qc.json']:
  rel=('data/' if n=='bank.json' else 'results/')+n
  files[n]=sha((root/rel).read_bytes())==sha((out/rel).read_bytes())
 (H/'replay-check.json').write_text(json.dumps(files,indent=2))
 print(files)
if __name__=='__main__':run()
