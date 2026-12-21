"""Rehydrate only pinned public assets for the release. No token needed."""
import collect as c
import shutil,sys
from pathlib import Path
def main():
 if c.L.exists():raise RuntimeError('Use a fresh checkout with no adjacent patch-lab directory')
 meta=c.read(c.R/'results'/'locked.json')
 c.models=[m for m in c.models if 'patch-lab/raw/'+m+'.jsonl' in meta]
 c.inputs()
 d=c.read(c.L/'inputs.json');jobs=[]
 for path in meta:
  if not path.startswith('patch-lab/clients/'):continue
  _,_,i,f=path.split('/',3)
  jobs.append(('https://raw.githubusercontent.com/'+d[i]['repo']+'/'+d[i]['base']+'/'+f,c.L/'clients'/i/f))
 c.download(jobs)
 for path,v in meta.items():
  if path.startswith('patch-lab/') and not path.endswith(('/predictions.json','/exclusions.json')):
   p=c.L/path.split('/',1)[1]
   if not p.exists() or c.digest(p)!=v:raise RuntimeError('Input differs from published run: '+path)
 shutil.copyfile(c.R/'results'/'locked.json',c.L/'locked.json')
 import synthesis,freeze
 synthesis.run();freeze.verify()
 c.outcomes()
 for m,v in c.read(c.R/'results'/'upstream.json').items():
  if c.digest(c.L/'results'/(m+'.json'))!=v['digest']:raise RuntimeError('Label mismatch: '+m)
 import replay
 replay.main()
if __name__=='__main__':main()
