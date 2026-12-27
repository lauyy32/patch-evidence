"""Prepare one historical classpath per defect, without reading any correctness marker."""
from common import *
repo=D/'behavior-amplification/patch_correctness'
projects=['JxPath','JacksonXml','JacksonDatabind']
def framework(p):return (base if p=='JxPath' else R/'framework/projects')/p
def prepare():
 ix={};vault={}
 for p in projects:
  db={z['bug.id']:z['revision.id.fixed'] for z in rows(framework(p)/'active-bugs.csv')}
  for f in sorted((repo/'prapr_src_patches_2.0'/p).glob('*/*/src.patch')):
   n,m=f.parts[-3:-1];t=p+'-'+n
   arm='v'+sha(t+'/'+m)[:14];vault[arm]=[p,n,m]
   ix.setdefault(t,dict(commit=db[n],arms={} ))['arms'][arm]=sha(binary(p,n,m))
 save(W/'index.json',ix);save(W/'vault.json',vault)
 print('tasks/arms',len(ix),len(vault))
def binary(p,n,m):
 return (repo/f'prapr_bin_patches_2.0/{p}/{n}/pool/{m}.class').read_bytes()
def jars(t,k):
 p=k.split('-')[0];root=framework(p);v=read(W/'index.json')[k]['commit']
 paths=[D/'behavior-amplification/evo.jar',D/'directional/drr/lib/junit-4.12.jar',D/'directional/drr/lib/hamcrest-core-1.3.jar']
 if p=='JxPath':
  paths+=sorted(f for f in (root/'lib').rglob('*.jar') if not f.name.startswith(('junit','xml-apis','xerces','ant-')))
 else:
  xml=(root/'build_files'/v/'maven-build.xml').read_text(encoding='utf8')
  paths+=[root/'lib'/x for x in sorted(set(re.findall(r'\$\{maven.repo.local\}/([^"]+\.jar)"',xml))) if x.startswith(('com/fasterxml/','org/codehaus/woodstox','javax/xml/bind'))]
 for f in paths:taradd(t,'lib/'+f.name,f.read_bytes())
def stage(t,k):
 p,n=k.split('-');v=read(W/'index.json')[k]['commit']
 patch=(framework(p)/'patches'/(n+'.src.patch')).read_bytes().decode('utf8','replace').replace('\r','')
 parts=re.split(r'(?m)^--- a/([^\n\t ]+).*\n\+\+\+ .*?\n',patch)
 edits={u:w.split('\ndiff --git ')[0] for u,w in zip(parts[1::2],parts[2::2]) if u.endswith('.java')}
 prod=re.split(r'(?<=/)(?:org|com)/',next(iter(edits)))[0]
 assert prod.startswith('src/'),prod
 src=git(p,'archive','--format=tar',v,'--',prod)
 fixes=[];bugs=[];suite=[]
 with tarfile.open(fileobj=io.BytesIO(src)) as a:
  for e in a:
   if not e.isfile() or not e.name.endswith(('.java','.java.in')):continue
   rel=e.name[len(prod):];assert '..' not in rel and rel[0]!='/' and ' ' not in rel
   b=a.extractfile(e).read()
   try:z=b.decode()
   except UnicodeDecodeError:z=b.decode('latin1')
   if rel.endswith('.in'):
    rel=rel[:-3];z=z.replace('@package@',rel.rsplit('/',1)[0].replace('/','.')).replace('@projectversion@','2.0.0').replace('@projectgroupid@','com.fasterxml.jackson.core').replace('@projectartifactid@','jackson-databind' if p=='JacksonDatabind' else 'jackson-dataformat-xml')
   dest=k+'/prod/'+rel;taradd(t,dest,z);fixes.append(dest)
   if e.name in edits:
    dest=k+'/bug/'+rel;taradd(t,dest,apply(z,edits[e.name]));bugs.append(dest)
 assert len(bugs)==len(edits)>0
 plan=['fix '+' '.join(fixes),'bug '+' '.join(bugs)]
 for g in ['1','2']:
  f=repo/f'tests_generated_for_2.0_dataset/evosuite/{p}/evosuite/{g}/{k}b-evosuite.{g}.tar.bz2'
  if not f.exists():continue
  with tarfile.open(f) as a:
   for e in a:
    if not e.name.endswith('_ESTest.java'):continue
    z=a.extractfile(e).read().decode('utf8','replace')
    pkg=re.search(r'package ([\w.]+);',z)[1]
    z=re.sub(r'(?m)^@RunWith.*$','',z);z=re.sub(r'extends [\w$]+_scaffolding','',z)
    name=Path(e.name).name;name0='gen'+g+'_'+str(len(suite));dest=k+'/'+name0+'/'+name
    taradd(t,dest,z);plan.append(name0+' '+dest);suite.append(name0+' '+pkg+'.'+name[:-5]+' *')
 taradd(t,k+'/plan','\n'.join(plan));taradd(t,k+'/suite','\n'.join(suite))
def work(k):
 f=A/f'{k}.tgz'
 if f.exists():return
 try:
  buf=io.BytesIO()
  with tarfile.open(fileobj=buf,mode='w') as t:
   jars(t,k);taradd(t,'Build.java',(R/'Build.java').read_bytes());taradd(t,'tasks',k)
   stage(t,k)
  with (A/f'{k}.log').open('wb') as log:
   z=sp.run(cmd('javac Build.java; java -XX:ActiveProcessorCount=2 -Xmx920m Build; tar czf - out'),input=buf.getvalue(),stderr=log,stdout=sp.PIPE,timeout=170,check=True)
  f.write_bytes(z.stdout);print(k,len(z.stdout),flush=True)
 except Exception as e:print(k,'failed',str(e)[:250],flush=True)
if __name__=='__main__':
 if not (W/'index.json').exists():prepare()
 with cf.ThreadPoolExecutor(3) as pool:list(pool.map(work,sys.argv[1:] or list(read(W/'index.json'))))
