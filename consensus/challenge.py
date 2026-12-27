"""Second freeze. Run only on offline, short-lived workers."""
from lib import *
extra=dict(markdown=['mistune'],grapheme=['regex'],toml=['tomli'],uri=['uri-template'],week=['isoweek'],semver=['semver','semantic-version'])
py='python@sha256:df5f432ededef71dda688441d1e57f631b2427541ac6cce5cf65da41745d3f76'
def runpy(inputs,log):
 buf=io.BytesIO()
 with tarfile.open(fileobj=buf,mode='w') as t:
  for p in [Path('pyadapter.py'),*Path('wheels').glob('*.whl')]:t.add(p,arcname=p.as_posix())
  data=txt(dict(names=extra,inputs=inputs)).encode()
  h=tarfile.TarInfo('data');h.size=len(data);t.addfile(h,io.BytesIO(data))
 cmd='set -e; cd /tmp; tar xf -; python -m pip install --no-cache-dir --no-index --target=/libdeps/p wheels/*.whl >&2; PYTHONPATH=/libdeps/p python pyadapter.py'
 args=['docker','run','--rm','--network','none','--read-only','--cap-drop','ALL','--security-opt','no-new-privileges','--user','65534:65534','--memory','1300m','--cpus','2','--pids-limit','90','--tmpfs','/tmp:rw,nosuid,nodev,size=400m','--tmpfs','/libdeps:rw,exec,nosuid,nodev,size=120m,mode=1777','-i','--entrypoint','sh',py,'-c',cmd]
 with open(log,'wb') as err:return json.loads(sp.run(args,input=buf.getvalue(),stderr=err,stdout=sp.PIPE,check=True,timeout=240).stdout)
def execute():
 check('pilot');check('stress')
 sp.run(['tar','-cf','modules.tar','node_modules'],check=True)
 raw=read('cases.json');pairs=read('twins.json');enc=read('encoded.json')
 for order,suffix in ((1,'f'),(-1,'r')):
  for typ,names in [('p',extra),('j',refs)]:
   stem='trial'+typ+suffix
   inputs={d:(([x['x'] for x in raw[d]] if typ=='p' else [])+[x[k] for k in 'ab' for x in pairs[d]])[::order] for d in refs}
   for d in refs:inputs[d]=(inputs[d][::order]+enc[d])[::order]
   if typ=='p':out=runpy(inputs,stem+'.log')
   else:
    files={'data':txt(dict(inputs=inputs,names=names)).encode(),'deps.tar':Path('modules.tar'),'driver.mjs':Path('driver.mjs')}
    response=isolated(node,files,'tar xf deps.tar --no-same-owner; node driver.mjs',stem+'.log')
    out=json.loads(response.rsplit('RESULT ',1)[-1])
   for d,ns in names.items():
    for n in ns:assert len(out[n])==len(inputs[d]),n
   print(stem,len(out),sum(map(len,out.values())));save(stem+'.json',out)
if __name__=='__main__':
 if sys.argv[1]=='freeze':
  check('pilot')
  mark('stress',['pilot.lock','matrix.csv','forward.json','reverse.json','twins.py','twins.json','replacements.json','CHALLENGE.md','challenge.py','pyadapter.py','grade.py','encoded.json','reduce_input.py',*Path('ucd').glob('*.txt'),*Path('wheels').glob('*.whl')])
 elif sys.argv[1]=='run':execute()
 elif sys.argv[1]=='smoke':
  print(runpy(dict(markdown=['hi'],grapheme=['ab'],toml=['x=1','??'],uri=[['{x}',{'x':'ok'}]],week=['2023-01-01'],semver=[['1.0.0','2.0.0']]),'pcheck.log'))
