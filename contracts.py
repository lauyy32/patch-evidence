"""Locate historical test clients by package convention, independently of outcomes."""
from collect import *
def clients(file):
 p=Path(file); name='test_'+p.name
 if p.name=='__init__.py':name='test_'+p.parent.name+'.py'
 paths=[p.parent/'tests'/name]
 if file.startswith('django/'):
  packages={'db/models':'queries','forms':'forms_tests','utils':'utils_tests','contrib/admin':'admin_views','core/management':'admin_scripts','core/validators':'validators','db/migrations':'migrations','urls':'urlpatterns','template':'template_tests'}
  k=next((v for s,v in packages.items() if file.startswith('django/'+s)),p.parent.name)
  paths=[Path('tests')/k/'tests.py',Path('tests')/k/name,Path('tests')/(p.stem+'_tests')/'tests.py']
 elif file.startswith('requests/'):paths=[Path('tests/test_requests.py'),Path('tests/test_utils.py')]
 elif file.startswith('lib/matplotlib/'):paths=[Path('lib/matplotlib/tests')/name]
 elif file.startswith('src/_pytest/'):paths=[Path('testing')/name]
 elif file.startswith('xarray/'):paths=[Path('xarray/tests')/name]
 elif file.startswith('sphinx/'):paths=[Path('tests')/name,Path('tests')/('test_ext_'+p.stem+'.py')]
 elif file.startswith('src/flask/'):paths=[Path('tests/test_basic.py')]
 elif file.startswith('seaborn/'):paths=[Path('tests')/name]
 return sorted(set(f.as_posix() for f in paths))
def main():
 d=read(L/'inputs.json');jobs={}
 for i,a in d.items():
  for t in a['patches'].values():
   if not (L/'base'/i/t['file']).exists():continue
   for f in clients(t['file']):
    path=L/'clients'/i/f
    jobs[path]='https://raw.githubusercontent.com/'+a['repo']+'/'+a['base']+'/'+f
 def task(p):
  if p.is_file():return 1
  for _ in range(2):
   try:
    with net.urlopen(jobs[p],timeout=15) as r:
     b=r.read(2500001)
     if len(b)>2500000 or (r.headers.get('Content-Length') and int(r.headers['Content-Length'])!=len(b)):continue
    p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b);return 1
   except Exception as e:
    if getattr(e,'code',0)==404:break
  return 0
 with cf.ThreadPoolExecutor(9) as ex:print('historical test modules',sum(ex.map(task,jobs)),len(jobs))
if __name__=='__main__':main()
