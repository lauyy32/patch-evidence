"""Execute in isolated JVMs. One loader per candidate and fixture, two orders."""
from extend import *
import gzip
exports=' '.join('--add-exports=java.base/jdk.internal.org.objectweb.asm'+s+'=ALL-UNNAMED' for s in ('','.tree','.tree.analysis'))
def output(k,stage):
 name='adapted' if stage=='control' and k.startswith('JxPath') else stage
 if name=='adapted' and k=='JxPath-13':name='bounded'
 return A/(name+'-'+k+'.gz')
def run(k,stage):
 dest=output(k,stage)
 if dest.exists():return
 p,n=k.split('-'); root=framework(p);idx=read(W/'index.json')
 buf=io.BytesIO()
 with tarfile.open(fileobj=buf,mode='w') as t:
  libs(t,k);collect(t,k,bundle(k))
  taradd(t,'targets',(root/'modified_classes'/(n+'.src')).read_bytes())
  taradd(t,'Observe.java',(R/'Observe.java').read_bytes())
  extra=''
  if p=='JxPath' and n!='1':
   import zipfile
   with zipfile.ZipFile(next((root/'lib').rglob('xerces-2.4.0.jar'))) as z:
    for name in z.namelist():
     if name.startswith('org/w3c/dom/ls/') and name.endswith('.class') and '..' not in name and not name.endswith('DOMImplementationLS.class'):
      taradd(t,'legacy/'+name,z.read(name))
   extra='--patch-module java.xml=legacy'
  taradd(t,'blocked','\n'.join(read(W/'blocked.json').get(k,[])))
  arms=['fix','bug']
  if stage!='control':
   arms=sorted(idx[k]['arms']);vault=read(W/'vault.json')
   for arm in arms:
    b=binary(*vault[arm]);assert sha(b)==idx[k]['arms'][arm]
    taradd(t,arm+'.class',b)
   if stage=='blind':
    bank=read(W/'bank.json')[k]
    if not bank:dest.write_bytes(gzip.compress(b'',mtime=0));return
    taradd(t,'bank','\n'.join(f'{u} {m}' for u,m in bank))
   else:
    assert stage=='confirm'
    plan=read(O/'confirm.json')[k]
    arms=sorted(plan)
    if not arms:dest.write_bytes(gzip.compress(b'',mtime=0));return
    for a in arms:taradd(t,a+'.plan','\n'.join(f'{u} {m}' for u,m in plan[a]))
 script=f'javac {exports} -cp "lib/*" Observe.java; '
 for rep in [0,1]:
  script+=f'echo REP {rep}; '
  for a in (arms if not rep else arms[::-1]):
   assert re.fullmatch(r'[\w-]+',k) and re.fullmatch(r'\w+',a)
   if stage=='confirm':script+=f'cp {a}.plan bank; '
   script+=f'timeout 75 java {extra} {exports} -XX:ActiveProcessorCount=2 -Xmx680m -Xss1m -Dfile.encoding=UTF-8 -Duser.timezone=UTC -Duser.language=en -Duser.country=US -cp ".:lib/*" Observe {k} {rep} {a} || echo STOP {a} $?; '
 with dest.with_suffix('.err').open('wb') as err:
  z=sp.run(cmd(script),input=buf.getvalue(),stdout=sp.PIPE,stderr=err,timeout=700,check=True)
 dest.write_bytes(gzip.compress(z.stdout,mtime=0))
 print(stage,k,z.stdout.count(b'R\t'),z.stdout.count(b'BAD '),z.stdout.count(b'STOP '),flush=True)
if __name__=='__main__':
 stage=sys.argv[1]
 if stage!='control':
  from freeze import check
  check('protocol')
  if stage=='confirm':check('prediction')
 keys=sys.argv[2:] or sorted(read(W/'index.json'),key=lambda t:-len(read(W/'index.json')[t]['arms']))
 with cf.ThreadPoolExecutor(3) as pool:list(pool.map(lambda k:run(k,stage),keys))
