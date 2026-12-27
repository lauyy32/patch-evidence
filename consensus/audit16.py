"""Exploratory panel and topic checks. Only use rows with known score symbols."""
from lib import *
from itertools import combinations
from challenge import extra
def audit(m,events):
 items={(r['domain'],r['ix']):r for r in events if r['phase']=='O'}
 out=[];other=[]
 for d,ns in refs.items():
  block=[r for r in m if r['domain']==d]
  def ranks(train):
   score=[sum(x['answers'][j]=='T' for x in train)/len(train) for j in range(len(ns))]
   return score,sorted(range(len(ns)),key=lambda j:(-score[j],ns[j]))[:3]
  for fold in range(5):
   score,_=ranks([x for x in block if int(x['fold'])!=fold])
   for r in block:
    if int(r['fold'])!=fold:continue
    v=items[d,r['ix']]
    for js in combinations(range(len(ns)),3):
     s=[r['answers'][j] for j in js]
     if not s[0].isdigit() or len(set(s))>1:continue
     out.append(dict(domain=d,ix=r['ix'],source=r['id'],fold=fold,engines='|'.join(ns[j] for j in js),floor=min(score[j] for j in js),isTop=set(js)==set(map(int,r['judges'])),otherCorrect=r['answers'].count('T'),pyCorrect=v['rawPy'].count('T'),normalizedCorrect=sum(v['rep'][j]=='T' for j in js)))
  for topic in sorted(set(x['topic'] for x in block)):
   train=[r for r in block if r['topic']!=topic]
   score,js=ranks(train)
   test=[r for r in block if r['topic']==topic]
   votes=[[r['answers'][j] for j in js] for r in test]
   other.append(dict(domain=d,topic=topic,n=len(test),judges=''.join(map(str,js)),floor=score[js[-1]],
    topMiss=sum(v[0]!='T' for v in votes),unknownInPanel=sum('?' in v for v in votes),
    shared=sum(len(set(v))==1 and v[0].isdigit() for v in votes)))
 return {'witnesses.csv':out,'topics.csv':other}
def independent():
 # Separate digit-string comparison for all semver labels, no floating-point or int conversion.
 def key(x):
  a,sep,b=x.partition('+')[0].partition('-')
  def field(s):return (0,len(s),s) if s.isdigit() else (1,s)
  return tuple(map(field,a.split('.'))),not sep,tuple(map(field,b.split('.')))
 raw=read('cases.json');tw=read('twins.json')
 for d,orig in raw.items():
  z=[txt(q['x']) for q in orig]+[txt(q[k]) for q in tw[d] for k in 'ab']
  assert len(z)==len(set(z))
 n=0
 for seq,pairs in [(raw['semver'],[('x','ok')]),(tw['semver'],[('a','y'),('b','z')])]:
  for q in seq:
   for x,y in pairs:
    u,v=map(key,q[x]);assert [int(u>v)-int(u<v)]==q[y];n+=1
 print('checked semver labels',n)
if __name__=='__main__':
 independent()
 for p,data in audit(rows('matrix.csv'),rows('judgments.csv')).items():write(p,data)
