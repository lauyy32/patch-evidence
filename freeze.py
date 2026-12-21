from collect import *
def files():
 return (sorted(R.glob('*.py'))+[R/'protocol.md',R/'design.md',R/'panel.json']+
   [L/t for t in ('predictions.json','identity.json','calibration.json','inputs.json','exclusions.json','Lite.parquet','Verified.parquet')]+
   sorted(p for name in ('base','clients','raw') for p in (L/name).rglob('*') if p.is_file()))
def hashes():return {f.relative_to(R.parent).as_posix():digest(f) for f in files()}
def verify():
 lock=read(L/'locked.json')
 for f,v in lock.items():
  if f.startswith('patch-evidence/'):path=R/f.split('/',1)[1]
  else:path=L/f.split('/',1)[1]
  if digest(path)!=v:raise RuntimeError(f)
if __name__=='__main__':
 if (L/'results').exists() or (L/'locked.json').exists():raise RuntimeError('Use a fresh workspace')
 save(L/'locked.json',hashes());verify();print('sealed',digest(L/'locked.json'))
