"""Check frozen data and rebuild results in a temporary sibling workspace."""
from collect import R,L,read,digest
import shutil,tempfile,subprocess,sys,os
def main():
 with tempfile.TemporaryDirectory() as root:
  src=R.__class__(root)/'patch-evidence';lab=src.parent/'patch-lab'
  shutil.copytree(R,src,ignore=shutil.ignore_patterns('.git','__pycache__','results','*.zip'))
  shutil.copytree(L,lab,ignore=shutil.ignore_patterns('__pycache__','*.zip','results'))
  for name in ['predictions.json','exclusions.json']:
   (lab/name).unlink(missing_ok=True)
  commands=['test_engine.py','synthesis.py','score.py','audit.py','followup.py','inherited.py','observe_client.py']
  for n in commands:
   if n=='score.py':
    assert digest(lab/'predictions.json')==read(R/'results'/'locked.json')['patch-lab/predictions.json']
    shutil.copytree(L/'results',lab/'results')
   r=subprocess.run([sys.executable,n],cwd=src,env={**os.environ,'PYTHONIOENCODING':'utf-8'},stdout=subprocess.PIPE)
   if r.returncode:raise RuntimeError(n)
   print(n,'OK',flush=True)
  saved=sorted((R/'results').glob('*'))
  assert len(saved)>=11
  for p in saved:assert digest(p)==digest(src/'results'/p.name),p.name
  print('identical result files',len(saved))
if __name__=='__main__':main()
