from build import *
import gzip
exports=' '.join('--add-exports=java.base/jdk.internal.org.objectweb.asm'+s+'=ALL-UNNAMED' for s in ('','.tree','.tree.analysis'))
classpath='.:lib/junit-4.12.jar:lib/hamcrest-core-1.3.jar:lib/*'
def collect(i):
 if i<0:
  j=next(n for n,v in enumerate(read(old/'data/batches.json')) if 'Math-2' in v)
  fs=[old/f'build/{w}{j}.tar.gz' for w in ('bin','new')]
 else:fs=[A/f'bin{i}.tar.gz']
 data={}
 for f in fs:
  with tarfile.open(f) as t:
   names=set(t.getnames())
   for e in t:
    if not e.isfile() or i<0 and not e.name.startswith('out/Math-2/'):continue
    w=e.name.split('/')
    assert w[0]=='out' and '..' not in w and '' not in w
    if w[2]=='suite' or '/'.join(w[:3])+'/OK' in names:data[e.name]=t.extractfile(e).read()
 return data
def run(i,mode):
 target=A/f'{mode}{i}.gz'
 if target.exists():return
 tasks=read(W/'batches.json')[i] if i>=0 else ['Math-2']
 data=collect(i);ix=read(W/'index.json');vault=read(W/'vault.json')
 script='';buf=io.BytesIO()
 with tarfile.open(fileobj=buf,mode='w') as t:
  taradd(t,"exclude",(W/"exclude.txt").read_bytes());jars(t);taradd(t,'Amp.java',(R/'Amp.java').read_bytes())
  for n,b in data.items():taradd(t,n,b)
  for task in tasks:
   if i>=0:
    project=task.split('-')[0];commit=ix[task]['commit']
    names=git(project,'ls-tree','-r','--name-only',commit,'--','src').decode().splitlines()
    for name in names:
     found=re.match('^src/(?:main/)?(?:java/|resources/)?((?:org|com)/[A-Za-z0-9_./-]+[.]properties)$',name)
     if found and '..' not in name:taradd(t,'out/'+task+'/fix/'+found[1],git(project,'show',commit+':'+name))
   if mode=='blind':
    arms=sorted(ix[task]['arms'])
    bank=read(W/'bank.json')[task]
    if not bank:continue
    taradd(t,'out/'+task+'/bank','\n'.join(u+' '+str(m) for u,m in bank))
    for a in arms:
     p,n,w=vault[a];b=(repo/f'prapr_bin_patches_2.0/{p}/{n}/pool/{w}.class').read_bytes()
     assert sha(b)==ix[task]['arms'][a]
     taradd(t,'out/'+task+'/'+a+'.class',b)
   else:
    arms=['fix','bug']
    if i<0:arms+=sorted(k for k in read(old/'data/Math-2.json') if k.startswith('v'))
   if i>=0 and task in ('Jsoup-17','Jsoup-24','Jsoup-64'):
    extra='''import org.jsoup.Jsoup;
public class PublicProbe {
 public void test00(){Amp.val(Jsoup.parse("<p>alpha</p>").text(),"p");}
 public void test01(){Amp.val(Jsoup.parse("<div>a<b>b</b>c</div>").outerHtml(),"p");}
 public void test02(){Amp.val(Jsoup.parse("<table><tr><td>a</td></tr></table>").text(),"p");}
 public void test03(){Amp.val(Jsoup.parse("<a href='/x'>a&amp;b</a>","http://example.org").outerHtml(),"p");}
 public void test04(){Amp.val(Jsoup.parse("<script>x<y</script><p>z</p>").text(),"p");}
 public void test05(){Amp.val(Jsoup.parse("<!doctype html><title>abc</title><body>def").title(),"p");}
}'''
    taradd(t,task+'/PublicProbe.java',extra)
    suite=data['out/'+task+'/suite'].decode()
    taradd(t,'out/'+task+'/suite',suite+'\ngenP PublicProbe *')
    script+=f'mkdir -p out/{task}/genP; javac {exports} -cp "out/{task}/fix:." -d out/{task}/genP {task}/PublicProbe.java; touch out/{task}/genP/OK; '
   assert re.fullmatch('[A-Za-z0-9,-]+',task+','.join(arms))
   for rep in [0,1]:
    for h in range(0,len(arms),4):
     group=arms[h:h+4]
     if rep:group=group[::-1]
     script+=f'echo REP {rep}; timeout 65 java {exports} -XX:ActiveProcessorCount=2 -Xmx620m -Xss768k -Dfile.encoding=UTF-8 -Duser.language=en -Duser.country=US -Duser.timezone=UTC -cp "{classpath}" Amp {task} {rep} {",".join(group)} || echo STOP {task} {rep} $?; '
 with (A/f'{mode}{i}.err').open('wb') as err:
  start=time.time()
  z=sp.run(cmd('javac '+exports+' Amp.java; '+script),input=buf.getvalue(),stderr=err,stdout=sp.PIPE,timeout=1100,check=True)
  target.write_bytes(gzip.compress(z.stdout,compresslevel=4,mtime=0))
  print(mode,i,round(time.time()-start),*[z.stdout.count(q) for q in (b'R\t',b'TIME\t',b'BAD\t',b'STOP ')],flush=True)
def traces(mode):
 for i in ([-1] if mode=='dev' else range(10)):
  for l in gzip.decompress((A/f'{mode}{i}.gz').read_bytes()).decode(errors='replace').splitlines():
   if l.startswith('REP '):rep=int(l[-1])
   if l.startswith('R\t'):
    _,task,arm,u,m,sites,flags,status,obs=l.split('\t')
    yield task,arm,u,int(m),rep,sites,flags,status,dict(v.split('=',1) for v in obs.split(';') if v)
if __name__=='__main__':
 mode=sys.argv[1];assert mode in ('control','blind','dev')
 if mode=='blind':
  for k,h in read(R/'protocol.lock').items():assert sha((R/k).read_bytes())==h,k
 with cf.ThreadPoolExecutor(3) as pool:list(pool.map(lambda i:run(i,mode),[-1] if mode=='dev' else list(map(int,sys.argv[2:])) or range(10)))
