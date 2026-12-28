"""Project-agnostic, finite source observations. No repository code is executed."""
import re,math
from functools import lru_cache
from collections import Counter,defaultdict
from partition import h
SKIP=set('for var the new all but use not and case with this self int str true false static default break return bool void or let set get public private import from else null none def end error err nil const try type string log func class function interface test file value data when should support must add name can change a'.split())
SKIP.update("if to in as by do is at be it out go api method let up than via also on value off main check test tests final key them each no has when with more new fix allow src need an could without code time id user existing value below problem line can with should from before after any using implementation my input output correct same which while possible into file use instead would like change typescript python where only create we example message then enum try they add catch but what while there does switch else elif actual currently throws how".split())
TOKEN=re.compile(r'[A-Za-z_][A-Za-z_0-9]*|[0-9]+(?:\.[0-9]+)?')
WORD=re.compile(r'["\x27]\s*([^"\'\n]{2,90})\s*["\x27]')
CALL=re.compile(r'\b([a-zA-Z_$][\w$]*)\s*\(')
FLOW=re.compile(r'\b(if|elif|unless|when|case|switch|while|catch|except|throw|raise|return|yield)\b|(?:==|!=|<=|>=|&&|\|\|)')
SOURCE=re.compile(r'\.(?:js|jsx|ts|tsx|mjs|cjs|py|pyi|rs|c|h|cpp|cc|hpp|go|rb|java|php|vue|cs|scala|kt|lua|svelte|swift|ex|exs|dart|m|mm|sh|clj|zig)$',re.I)
AUX=re.compile(r'(^|[/_.-])(tests?|specs?|fixtures?|testing|benchmark|examples?|mocks?|vendor|node_modules|third_party|demo|scripts?|debug|repro\w*)([/_.-]|$)|(?:Test|Tests|Spec)\.\w+$')
def words(s):
 return {v for v in TOKEN.findall(s.lower()) if 2<=len(v)<=70 and v not in SKIP}
@lru_cache(maxsize=2)
def anchors(s):
 # Index the literal spelling, without using any candidate, developer resolution or evaluation tests.
 a=words(s);hard=set();lines={}
 for i,line in enumerate(s.splitlines()):
  for v in words(line):lines.setdefault(v,i+1)
  if re.search(r'\b(shall|must|should|instead|expect\w*|introduce\w*|returns?|needs?|required|allow\w*|support\w*|when|if)\b',line,re.I):
   hard.update(words(line))
  for b in re.findall(r'[\x60"\'“]([^\x60"\'”]{1,180})[\x60"\'”]',line):hard.update(words(b))
 return a,hard,lines
def read_patch(patch):
 # Positive/negative observations on the same base revision. Absolute source spans for removals.
 if len(patch)>300000:patch=patch[:300000];truncated=True
 else:truncated=False
 files=set();code=set();sites=set();lines=set();tokens=set();effects=defaultdict(set)
 raw=Counter();path=None;valid=not truncated;pos=0;old=""
 for l in patch.splitlines():
  if l.startswith('diff --git '):path=None;continue
  if l.startswith('--- '):old=l[4:].split('\t')[0].strip();continue
  if l.startswith('+++ '):
   f=l[4:].split('\t')[0].strip()
   if f=='/dev/null':f=old
   f=re.sub('^[ab]/','',f)
   files.add(f);path=None
   if SOURCE.search(f) and not AUX.search(f) and not f.endswith(('.min.js','.pb.go')):
    code.add(f);path=f
   continue
  if not path:continue
  if l.startswith('@@ '):
   m=re.match(r'@@ -(\d+)',l);pos=int(m[1]) if m else 0
   raw['hunks']+=1;continue
  if not l or l[0] not in '+- ':continue
  i=pos;neg=l[0]=='-'
  if l[0]!='+':pos=i+1
  if l[0]==' ':continue
  line=l[1:].strip()
  if not line or line.startswith(('//','#','/*','* ','<!--')):continue
  if len(line)>2000 or len(lines)>2200:valid=False;continue
  s=l[0];raw[s]+=1
  txt=''.join(line.split())
  lines.add(s+txt)
  site=path+'@'+str(i)
  sites.add(site)
  w=words(line);tokens.update(s+v for v in w)
  roles=[]
  for k in set(CALL.findall(line.lower()))-SKIP:
   if k not in ('if','while','switch','catch','match'):roles.append(('call',k))
  m=FLOW.search(line)
  if m:
   kind={'return':'exit','yield':'exit','throw':'raise','raise':'raise'}.get(m[0],'guard')
   roles.extend((kind,t) for t in w)
  for z in WORD.findall(line):
   z=z.strip()
   if z:roles.append(('literal',z))
  # A call, branch, returned/raised symbol or literal is tied to its owning source file.
  for k,v in roles:
   effects[(path,k,v)].add(s)
  for v in w:effects[(path,'symbol',v)].add(s)
 # Remove pure reshuffling when the same effect is present on both sides.
 facts={(p,k,v,next(iter(signs))) for (p,k,v),signs in effects.items() if len(signs)==1}
 return dict(files=files,code=code,sites=sites,lines=lines,tokens=tokens,facts=facts,
             sizes=[len(patch),len(files),len(code),len(sites),len(lines),len(tokens),raw['hunks'],raw['+'],raw['-'],int(valid)],
             complete=valid)
def compact(x):return [x[t] for t in ('code','sites','lines','tokens','facts')]
def donors(q):
 obs=[];seen=set()
 for key,p in sorted(q['donors'].items()):
  x=read_patch(p);k=(frozenset(x['code']),frozenset(x['lines']))
  if x['complete'] and x['code'] and k not in seen:obs.append(x);seen.add(k)
 return obs
def infer(q,obs):
 a,hard,lineno=anchors(q['issue'])
 n=len(obs);rules=[]
 if n<6:return rules
 # Classify cues by which independent issue passage mentions the interface or effect.
 support=Counter(r for x in obs for r in x['facts'])
 for (p,k,v,s),count in sorted(support.items()):
  if count<3 or sum(p in x['code'] for x in obs)<max(4,n*.2):continue
  if re.search(r'(?i)(?:example|_test\b|test[_A-Z]|repro|demo|debug|verif[y_]|mock|sample|solution|experiment)',p.split('/')[-1]):continue
  cue=words(v)&a
  if not cue or (k=='literal' and v.lower() not in q['issue'].lower()):continue
  anchor=min(cue,key=lambda x:(x not in hard,-len(x),x))
  idx=[i for i,x in enumerate(obs) if p in x['code']]
  yes=[i for i in idx if (p,k,v,s) in obs[i]['facts']]
  no=sum((p,k,v,'-' if s=='+' else '+') in obs[i]['facts'] for i in idx)
  # Within-file conditional support, plus out-of-file bypass evidence.
  stable=all(sum(j%2==z for j in yes)*2>=max(1,sum(j%2==z for j in idx)) for z in (0,1))
  active=bool(stable and count>=4 and count*3>=len(idx)*2 and not no)
  rules.append([p,k,v,s,lineno.get(anchor,0),anchor in hard,count,len(idx),n,no,active])
 return rules
def ratios(a,b):
 c=len(a&b)
 return [c/max(1,len(a|b)),c/max(1,len(a)),c/max(1,len(b))]
def sim(x,others):
 z=[]
 for i in range(5):
  u=compact(x)[i];b=[ratios(u,compact(y)[i]) for y in others]
  for col in zip(*(b or [[0]*3])):z.extend([sum(col)/len(col),max(col),min(col)])
 return z
def measure(x,rules,gate=True):
 by=defaultdict(list);viol=[]
 for i,(p,k,v,s,line,hard,count,freq,n,no,active) in enumerate(rules):
  if gate and (not active or not x['complete']):continue
  # A different file can implement the same obligation. Require contact with the scope,
  # or a path used in at least 3/4 of the donor implementations.
  within=p in x['code']
  if gate and not within and 4*freq<3*n:continue
  hit=(p,k,v,s) in x['facts']
  flip=(p,k,v,'-' if s=='+' else '+') in x['facts']
  if not hit:viol.append(i)
  for g in ('any',k,s,'named' if hard else 'weak','inside' if within else 'outside',
            'common' if count*4>=n*3 else 'local'):
   by[g].append((int(hit),int(flip),count/n))
 z=[]
 for g in ('any','symbol','call','guard','literal','exit','raise','+','-','named','weak','inside','outside','common','local'):
  b=by[g];m=max(1,len(b));miss=[w for y,_,w in b if not y]
  z.extend([len(b),len(miss),len(miss)/m,max(miss,default=0),sum(miss)/m,sum(t for _,t,_ in b)/m])
 return z,viol,len(by['any'])
def features(q,obs,rules,dev,x):
 a,b,_=anchors(q['issue'])
 lex=[t[1:] for t in x['tokens']]
 base=x['sizes']+ratios(set(lex),a)+ratios(set(lex),b)
 peer=sim(x,obs)
 ref=sim(x,[dev])
 sig,viol,n=measure(x,rules);loose=measure(x,rules,False)[0]
 return [base,peer,ref,sig,loose],viol,n
