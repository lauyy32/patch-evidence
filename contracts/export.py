"""Build compact public projections from the frozen workspace."""
from scope import *
import base64,gzip
def project():
 check('design');check('outputs');check('follow')
 save('anchors.json',list(source()))
 rows=[]
 for n,key in families():
  base=Path('modules')/key
  package=read(base/'package-lock.json')['packages']['node_modules/'+n]
  meta=read(Path('metadata')/(n.replace('/','_')+'.json'))
  v=package['version'];m=meta['versions'][v]
  assert package['integrity']==m['dist']['integrity']
  rows.append(dict(package=n,version=v,release=meta['time'][v],upstream=meta['repository']['url'],gitHead=m.get('gitHead',''),sri=package['integrity']))
 write('versions',rows)
 def compress(path,data):
  Path(path).write_bytes(base64.b64encode(gzip.compress(data,mtime=0))+b'\n')
 compress('follow.csv.gz.b64',Path('follow.csv').read_bytes())
 locks={k:(Path('modules')/k/'package-lock.json').read_text(encoding='utf8') for n,k in families()}
 compress('dependencies.json.gz.b64',json.dumps(locks).encode())
if __name__=='__main__':project()
