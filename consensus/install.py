from lib import *
import shutil
if not Path('package.json').exists():
 d={}
 for ns in refs.values():
  for n in ns:
   if n=='Intl':continue
   m=read('metadata/'+n.replace('/','_')+'.json')
   d[n]=m['dist-tags']['latest']
 save('package.json',dict(private=True,dependencies=d))
sp.run([shutil.which('npm'),'ci' if Path('package-lock.json').exists() else 'install','--registry=https://registry.npmjs.org','--no-audit','--ignore-scripts','--no-fund','--fetch-retries=2','--fetch-timeout=40000'],check=True)
