from common import *
repo=R/'patch_correctness'
old=D/'directional'
projs='Cli Codec Compress Csv Gson JacksonCore Jsoup'.split()
def jars(t):
 taradd(t,'lib/commons-lang-2.4.jar',(base/'Jsoup/lib/commons-lang/commons-lang/2.4/commons-lang-2.4.jar').read_bytes())
 for q in [R/'evo.jar',old/'drr/lib/junit-4.12.jar',old/'drr/lib/hamcrest-core-1.3.jar',base/'Math/lib/commons-discovery-0.5.jar',*sorted((base/'Compress/lib').rglob('*.jar')),*sorted((base/'Gson/lib').rglob('*.jar'))]:
  if q.name in ['evo.jar','junit-4.12.jar','hamcrest-core-1.3.jar','commons-discovery-0.5.jar','xz-1.8.jar','dec-0.1.2.jar','zstd-jni-1.3.4-3.jar','jsr305-3.0.0.jar'] and q.is_file() and 'lib/'+q.name not in t.getnames():taradd(t,'lib/'+q.name,q.read_bytes())
def index():
 tasks={};vault={}
 for p in projs:
  db={z['bug.id']:z['revision.id.fixed'] for z in rows(base/p/'active-bugs.csv')}
  for f in sorted((repo/'prapr_src_patches_2.0'/p).glob('*/*/src.patch')):
   n,m=f.parts[-3:-1];k=p+'-'+n
   b=(repo/'prapr_bin_patches_2.0'/p/n/'pool'/(m+'.class')).read_bytes()
   arm='v'+sha(k+'/'+m)[:14];vault[arm]=[p,n,m]
   tasks.setdefault(k,dict(commit=db[n],arms={} ))['arms'][arm]=sha(b)
 save(W/'vault.json',vault);save(W/'index.json',tasks)
 batches=[sorted(tasks,key=sha)[i::10] for i in range(10)]
 save(W/'batches.json',batches)
def stage(t,k,info):
 p,n=k.split('-');patch=(base/p/'patches'/(n+'.src.patch')).read_bytes().decode('utf8','replace').replace('\r','')
 parts=re.split(r'(?m)^--- a/([^\n\t ]+).*\n\+\+\+ .*?\n',patch)
 edits={u:v.split('\ndiff --git ')[0] for u,v in zip(parts[1::2],parts[2::2]) if u.endswith('.java')}
 prod=re.split(r'(?<=/)(?:org|com)/',next(iter(edits)))[0]
 assert prod.startswith(('src/','gson/')),prod
 src=git(p,'archive','--format=tar',info['commit'],'--',prod)
 fixes=[];bugs=[];suite=[]
 with tarfile.open(fileobj=io.BytesIO(src)) as a:
  for e in a:
   if not e.isfile() or not e.name.endswith(('.java','.java.in')):continue
   rel=e.name[len(prod):];assert '..' not in rel and rel[0]!='/' and ' ' not in rel
   b=a.extractfile(e).read()
   try:z=b.decode()
   except UnicodeDecodeError:z=b.decode('latin1')
   if rel.endswith('.in'):
    rel=rel[:-3];z=z.replace('@package@','com.fasterxml.jackson.core.json').replace('@projectversion@','2.0.0').replace('@projectgroupid@','com.fasterxml.jackson.core').replace('@projectartifactid@','jackson-core')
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
    z=z.replace('.Gson.Types.', '$Gson$Types.')
    pkg=re.search(r'package ([\w.]+);',z)[1]
    z=re.sub(r'(?m)^@RunWith.*$','',z);z=re.sub(r'extends [\w$]+_scaffolding','',z)
    name=Path(e.name).name;name0='gen'+g+'_'+str(len(suite));dest=k+'/'+name0+'/'+name
    taradd(t,dest,z);plan.append(name0+' '+dest);suite.append(name0+' '+pkg+'.'+name[:-5]+' *')
 taradd(t,k+'/plan','\n'.join(plan));taradd(t,k+'/suite','\n'.join(suite))
def work(i):
 f=A/f'bin{i}.tar.gz'
 if f.exists() and f.stat().st_size>500:return
 tasks=read(W/'batches.json')[i];d=read(W/'index.json')
 buf=io.BytesIO()
 with tarfile.open(fileobj=buf,mode='w') as t:
  jars(t);taradd(t,'Build.java',(R/'Build.java').read_bytes());taradd(t,'tasks','\n'.join(tasks))
  for k in tasks:
   try:stage(t,k,d[k])
   except Exception as e:print('STAGE',k,repr(e),flush=True)
 with (A/f'build{i}.log').open('wb') as log,f.open('wb') as out:
  sp.run(cmd('javac Build.java; java -XX:ActiveProcessorCount=2 -Xmx920m Build; tar czf - out'),input=buf.getvalue(),stderr=log,stdout=out,timeout=650,check=True)
 print(i,f.stat().st_size,flush=True)
if __name__=='__main__':
 index()
 with cf.ThreadPoolExecutor(3) as pool:list(pool.map(work,list(map(int,sys.argv[1:])) or range(10)))
