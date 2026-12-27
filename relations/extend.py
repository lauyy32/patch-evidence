"""Add developer tests with their original JUnit assertions and repair missing fixture dependencies."""
from build import *
C=R/'extended';C.mkdir(exist_ok=True)
F=R/'fixtures';F.mkdir(exist_ok=True)
def bundle(k):return (F if k.startswith('JxPath') else C)/(k+('.legacy' if k=='JxPath-1' else '')+'.tgz')
def libs(t,k):
 jars(t,k)
 if k.startswith('JxPath'):
  f=next((framework('JxPath')/'lib').rglob('xerces-1.2.3.jar' if k=='JxPath-1' else 'xerces-2.4.0.jar'))
  taradd(t,'lib/'+f.name,f.read_bytes())
def dev(t,k):
 p,n=k.split('-');v=read(W/'index.json')[k]['commit']
 names=set(re.findall(r'^--- ([\w.]+)::',(framework(p)/'trigger_tests'/n).read_text(encoding='utf8',errors='replace'),re.M))
 taradd(t,'names','\n'.join(sorted(names)))
 src=git(p,'archive','--format=tar',v,'--','src/test')
 with tarfile.open(fileobj=io.BytesIO(src)) as a:
  for e in a:
   if not e.isfile() or '..' in e.name:continue
   if p=='JxPath' and e.name.endswith('.xml'):taradd(t,'out/'+k+'/dev/'+e.name[9:],a.extractfile(e).read())
   if not e.name.endswith('.java'):continue
   name=re.sub(r'^src/test/(?:java/)?','',e.name)
   b=a.extractfile(e).read()
   try:z=b.decode()
   except UnicodeDecodeError:z=b.decode('latin1')
   taradd(t,'tests/'+name,z)
def collect(t,k,src):
 with tarfile.open(src) as ar:
  for e in ar:
   if e.isfile() and e.name.startswith('out/'+k+'/') and '..' not in e.name:
    taradd(t,e.name,ar.extractfile(e).read())
def extend(k):
 dest=bundle(k)
 if dest.exists():return
 try:
  buf=io.BytesIO()
  with tarfile.open(fileobj=buf,mode='w') as t:
   libs(t,k);dev(t,k)
   if k.startswith('JxPath') or not (A/(k+'.tgz')).exists() or '/fix 1' in (A/(k+'.log')).read_text(errors='replace'):
    stage(t,k);taradd(t,'tasks',k);taradd(t,'Build.java',(R/'Build.java').read_bytes().replace(b'"--release","8"',b'"-source","8","-target","8"'));start='javac Build.java; java -XX:ActiveProcessorCount=2 -Xmx900m Build; '
   else:collect(t,k,A/(k+'.tgz'));start=''
  script=start+f'''r=out/{k}; test -f $r/bug/OK; mkdir -p $r/dev; echo >>$r/suite; for name in $(cat names); do
 src=tests/$(echo "$name" | tr . /).java
 if javac -J-XX:ActiveProcessorCount=2 -J-Xmx650m -proc:none --release 8 -encoding UTF-8 -nowarn -cp "$r/fix:$r/dev:lib/*" -sourcepath tests -d $r/dev "$src" >&2; then echo "dev $name *" >>$r/suite; fi
 done; tar czf - out'''
  with dest.with_suffix('.log').open('wb') as log:
   z=sp.run(cmd(script),input=buf.getvalue(),stderr=log,stdout=sp.PIPE,timeout=200,check=True)
  dest.write_bytes(z.stdout);print(k,len(z.stdout),flush=True)
 except Exception as e:print('FAIL',k,str(e)[:140],flush=True)
if __name__=='__main__':
 keys=list(read(W/'index.json'))
 with cf.ThreadPoolExecutor(2) as pool:list(pool.map(extend,sys.argv[1:] or sorted(keys,key=lambda k:(not k.startswith('Jx'),not (A/(k+'.tgz')).exists(),k))))
