"""Matched follow-ups to probe public suite saturation. No reference results used."""
from lib import *
import datetime as dt
from urllib.parse import quote
def tags(name,required=None):
 out={}
 for l in Path('ucd',name+'.txt').read_text(encoding='utf8').splitlines():
  z=l.split('#')[0].strip()
  if not z:continue
  cols=[t.strip() for t in z.split(';')]
  if required and cols[1]!=required:continue
  a=cols[0].split('..');out.update(dict.fromkeys(range(int(a[0],16),int(a[-1],16)+1),cols[-1]))
 return out
def maps(cases):
 g=tags('GraphemeBreakProperty');e=tags('emoji-data','Extended_Pictographic');c=tags('DerivedCoreProperties','InCB');age=tags('DerivedAge')
 def cls(i):return (g.get(i,'Other'),i in e,c.get(i,'None'))
 groups=defaultdict(list)
 for j in age:
  if j<0xd800 or 0xdfff<j<0xe000 or 0xf8ff<j<0xfdd0 or 0xfdef<j<0xf0000 and j%65536<65534:groups[cls(j)].append(j)
 src=sorted({ord(i) for r in cases for i in r['x']})
 out=[]
 for reverse in [False,True]:
  version={}
  for i in src:
   group=sorted(groups[cls(i)],key=lambda j:(-float(age[j]) if reverse else float(age[j]),j))
   j=next((j for j in group if i!=j),i)
   assert cls(i)==cls(j)
   version[i]=j
  out.append(version)
 save('replacements.json',[[[i,j,age.get(j),cls(j)] for i,j in v.items()] for v in out])
 return out
def bumped(v,delta):
 s,b,t=v.partition('+')
 a,m,p=s.partition('-')
 return a+m+'.'.join(str(int(i)+delta) if i.isdigit() else i for i in p.split('.'))+b+t
def change(d,r,stress):
 x=r['x'];y=r['ok']
 if d=='markdown':
  assert '\r' not in x
  return x.replace('\n','\r' if stress else '\r\n'),y
 if d=='toml':
  if x.startswith('\ufeff'):return x,y
  return ('# \U0001f310 東京\r\n' if stress else '# hello\n')+x,y
 if d=='week':
  t=dt.date.fromisoformat(x)
  shift=(4000 if t.year<=100 else -1600) if stress else (3200 if t.year<=100 else 400)
  b=t.replace(year=t.year+shift);res=[y[0][0]+shift,y[0][1]]
  assert res==list(b.isocalendar()[:2])
  return b.isoformat(),[res]
 if d=='uri':
  p='東京/' if stress else 'base/'
  return [p+x[0],x[1]],[quote(p)+z for z in y]
 if d=='semver':
  add=10**22 if stress else 137
  return [bumped(v,add) for v in x],y
 if d=='grapheme':
  trans=gm[int(stress)]
  return x.translate(trans),[[s.translate(trans) for s in y[0]]]
 raise ValueError(d)
def main():
 global gm
 cases=read('cases.json');gm=maps(cases['grapheme']);out={}
 for d,items in cases.items():
  res=[];seen={txt(r['x']) for r in items}
  for i,r in enumerate(items):
   a,y=change(d,r,False);b,z=change(d,r,True)
   keys={txt(a),txt(b)}
   if len(keys)!=2 or keys&seen:continue
   seen.update(keys)
   res.append(dict(i=i,a=a,b=b,y=y,z=z))
  out[d]=res;print(d,len(res))
 save('twins.json',out)
if __name__=='__main__':main()
