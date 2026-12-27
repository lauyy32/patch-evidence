from lib import *
import datetime as dt,itertools,re,urllib.parse
sys.path.insert(0,str(Path('cmspec/test').resolve()))
from normalize import normalize_html
def prepare():
 pools={d:{} for d in refs}
 def add(d,label,group,x,ys,unit=None):
  h=txt(x)
  if h in pools[d]:
   assert set(map(txt,pools[d][h]['ok']))==set(map(txt,ys))
   return
  f=int(hashlib.sha256(txt([d,unit if unit!=None else x]).encode()).hexdigest(),16)%5
  pools[d][h]=dict(id=str(label),topic=group,x=x,ok=ys,fold=f)
 for row in read('commonmark.json'):
  add('markdown',row['example'],row['section'],row['markdown'],[normalize_html(row['html'])])
 for i,s in enumerate(Path('breaks.txt').read_text(encoding='utf8').splitlines()):
  test=s.split('#')[0].strip()
  if not test:continue
  seq=[''.join(chr(int(u,16)) for u in q.split() if u!='×') for q in test.split('÷') if q.strip()]
  x=''.join(seq)
  add('grapheme',i+1,'pair' if len(x)<=2 else 'context',x,[seq])
 def files(v):return set(Path('toml-test/tests/files-toml-'+v+'.0').read_text().splitlines())
 bad=0
 for f in sorted(files('1.0') & files('1.1')):
  if not f.endswith('.toml'):continue
  try:x=(Path('toml-test/tests')/f).read_bytes().decode('utf8')
  except UnicodeDecodeError:bad+=1;continue
  add('toml',f,f.split('/')[1],x,[f.startswith('valid/')])
 print('invalid byte sequences outside string API',bad)
 for p in ['spec-examples','extended-tests']:
  for group,c in read('uri-tests/'+p+'.json').items():
   for i,(x,y) in enumerate(c['testcases']):
    add('uri',group+'/'+str(i),group,[x,c['variables']],y if type(y)==list else [y],x)
 # 400-year cycle plus low years. Check Jan 4 construction against a separate library.
 for year in [*range(2,101),*range(1800,2200)]:
  for offset in range(-4,6):
   day=dt.date(year,1,1)+dt.timedelta(days=offset)
   thursday=day+dt.timedelta(days=3-day.weekday())
   iso=[thursday.year,1+(thursday-dt.date(thursday.year,1,1)).days//7]
   assert iso==list(day.isocalendar()[:2])
   add('week',day.isoformat(),'early' if year<101 else 'cycle',day.isoformat(),[iso],year)
 # Valid identifiers in increasing SemVer precedence, without assigning machine integer bounds.
 pre=['0','1','2','10','999999999999999','9007199254740991','9007199254740992','9007199254740993','9007199254740994','99999999999999999','100000000000000000','-','01a','1a','A','B','Z','a','a-','a.0','a.1','a.b','aa','alpha','alpha.1','beta','beta.2','beta.11','rc.1','z','']
 # '.': identifier separator. Order a.0..a.b before a- because 'a' < 'a-'.
 pre.remove('a-');pre.insert(pre.index('aa'),'a-')
 def prec(ver):
  v=ver.split('+')[0];core,sep,tail=v.partition('-')
  return tuple(map(int,core.split('.'))),not sep,tuple((0,int(i)) if i.isdigit() else (1,i) for i in tail.split('.'))
 versions=['1.2.3'+('-'+q if q else '') for q in pre]+['1.2.3+01','1.2.3+xyz','1.2.4','1.10.0','2.0.0']
 assert list(map(prec,versions))==sorted(map(prec,versions))
 for i,j in itertools.combinations(range(len(versions)),2):
  a,b=versions[i],versions[j];gold=int(prec(a)!=prec(b));x=[b,a] if (i+j)%2 else [a,b]
  g='large' if any(re.search(r'\d{16}',v) for v in x) else 'ordinary'
  add('semver',str(i)+'-'+str(j),g,x,[gold if (i+j)%2 else -gold])
 cases={k:list(v.values()) for k,v in pools.items()}
 print({k:len(v) for k,v in cases.items()})
 save('cases.json',cases)
if __name__=='__main__':prepare()
