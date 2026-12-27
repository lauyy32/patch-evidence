"""Answer-free canonical representatives. The decoder has no test labels."""
from lib import *
import datetime as dt
from urllib.parse import quote
from functools import lru_cache
from twins import tags
@lru_cache(None)
def graphemes():
 g=tags('GraphemeBreakProperty');e=tags('emoji-data','Extended_Pictographic')
 c=tags('DerivedCoreProperties','InCB');age=tags('DerivedAge')
 def cls(j):return g.get(j,'Other'),j in e,c.get(j,'None')
 reps={}
 for j in sorted(age,key=lambda i:(float(age[i]),i)):
  if 0xd800<=j<=0xdfff:continue
  reps.setdefault(cls(j),j)
 return lambda s:chr(reps[cls(ord(s))])
def versions(x):
 parts=[];nums=set();words=set()
 for v in x:
  a,sep,b=v.partition('+')
  core,d,tail=a.partition('-')
  fields=tail.split('.') if d else []
  parts.append((core,d,fields))
  for w in fields:(nums if w.isdigit() else words).add(w)
 ranks={v:str(i) for i,v in enumerate(sorted(nums,key=lambda s:(len(s),s)))}
 ranks.update({v:'z'+str(i).zfill(len(str(len(words)))) for i,v in enumerate(sorted(words))})
 return [core+d+'.'.join(ranks[w] for w in fields) for core,d,fields in parts]
def encode(d,x):
 if d=='markdown':return x.replace('\r\n','\n').replace('\r','\n')
 if d=='toml':
  import re
  return re.sub(r'\A#[^\x00-\x08\x0a-\x1f\x7f]*\r?\n(?!\ufeff)','',x,count=1)
 if d=='week':
  t=dt.date.fromisoformat(x)
  return t.replace(year=2000+t.year%400).isoformat()
 if d=='grapheme':return ''.join(map(graphemes(),x))
 if d=='uri':return [''.join(c if c.isascii() else quote(c) for c in x[0]),x[1]]
 if d=='semver':return versions(x)
 raise ValueError(d)
def decode(d,x,value):
 if value==None:return None
 if d=='week':
  y,w=value
  return None if y==None else [y+int(x[:4])-int(encode(d,x)[:4]),w]
 if d=='grapheme':
  if ''.join(value)!=encode(d,x):return None
  i=0;pieces=[]
  for part in value:
   pieces.append(x[i:i+len(part)]);i+=len(part)
  return pieces
 return value
def build(base,pairs):
 return {d:[encode(d,x) for x in [q['x'] for q in base[d]]+[q[k] for k in 'ab' for q in pairs[d]]] for d in refs}
if __name__=='__main__':save('encoded.json',build(read('cases.json'),read('twins.json')))
