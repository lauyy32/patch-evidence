"""Replay both locked evaluations and secondary diagnostics in a clean temporary directory."""
import sys,shutil,os,tempfile,subprocess,json,csv,hashlib
from collections import Counter
from pathlib import Path as P
def main():
 if not __debug__:raise RuntimeError('keep assertions enabled')
 root=P(__file__).resolve().parent
 def read(name):
  with open(name,encoding='utf8',newline='') as f:return list(csv.DictReader(f))
 def same(a,b):
  if a==b:return True
  try:return abs(float(a)-float(b))<=1.01e-7
  except (ValueError,TypeError):return False
 with tempfile.TemporaryDirectory() as td:
  for p in root.iterdir():
   if p.is_file() and p.name not in ['calls.csv','thin_pred.csv','test_pred.csv']:shutil.copyfile(p,P(td)/p.name)
  dest=P(td)
  for f in ('grade.py','multi_grade.py','follow.py','reason.py','bindcheck.py','explicit.py'):
   subprocess.run([sys.executable,'-B',f],cwd=td,check=True,capture_output=False)
  subprocess.run([sys.executable,'-B','-c','import compact,thin;compact.rebuild();thin.analyze()'],cwd=td,check=True,stdout=subprocess.DEVNULL)
  for f in ('summary','effects','other_summary','other_effects','posthoc','subgroups','reason','thinning'):
   orig,got=read(root/(f+'.csv')),read(dest/(f+'.csv'))
   assert len(orig)==len(got) and all(x.keys()==y.keys() and all(same(x[k],y[k]) for k in x) for x,y in zip(orig,got)),f
  key=lambda r:(r['key'],r['uid'],r['rule'])
  bad=read(dest/'failures.csv');z=read(dest/'narrow.csv')
  assert len(bad)==48 and Counter(map(key,bad))==Counter(map(key,z))
  assert Counter(r['status'] for r in z)=={'no-shape':45,'ambiguous':2,'fail':1}
  c=read(dest/'cohort.csv');e=read(dest/'multi_cohort.csv')
  assert not {r['repo'] for r in c}&{r['repo'] for r in e if r['status']=='use'}
  assert not {r['key'] for r in c}&{r['key'] for r in e}
  for p,v in json.loads((root/'release.lock').read_text()).items():
   assert hashlib.sha256((root/p).read_bytes()).hexdigest()==v,p
  print('OK: locked prediction pairs, summary tables, post-hoc controls, audit files')
if __name__=='__main__':main()
