"""Independent label path. No imports from the semantic learner. Generate by construction."""
from decimal import Decimal
import json
from pathlib import Path
def atoms():
 for k in ['maximum','exclusiveMaximum','minimum','exclusiveMinimum']:
  for p in [-2.25,0,7.5]:
   for i in [-1,0,1]:
    yield k,p,p+i/4,(i<0 if 'max' in k.lower() else i>0) or (i==0 and 'exclusive' not in k)
   yield k,p,False,True
 for k in ['Items','Properties','Length']:
  for n in [1,2,3]:
   for i in [n-1,n,n+1]:
    u=['🦊'+'a'*(i-1) if i else '','x'*i,'界'*i] if k=='Length' else [[0]*i] if k=='Items' else [{str(j):False for j in range(i)}]
    for x in u:
     yield 'min'+k,n,x,i>=n
     yield 'max'+k,n,x,i<=n
   for m in ['min','max']:yield m+k,n,None,True
 for divisor in ['0.01','0.05','0.2','0.07','0.003','0.1','0.3','2.5','7','1e-7']:
  for f in ['-7','-1','0','3','6','11','10.5','3.000000000001','0.000000000001']:
   a=Decimal(divisor);b=Decimal(f);u=float(a*b)
   assert Decimal(str(u))==a*b
   yield 'multipleOf',float(a),u,b==int(b)
 for typ,yes,no in [('integer',[2.0,0,-55],[True,2.5,'2']),('number',[0.01,27],[False,'1',None]),('string',['','β'],[12,None]),('object',[{},dict(x=1)],[[],None]),('array',[[],[False]],[{},None]),('boolean',[True,False],[1,0]),('null',[None],['',0])]:
  for x in yes:yield 'type',typ,x,True
  for x in no:yield 'type',typ,x,False
 for key in ['z','🌻','a.b']:
  for x in [0,False,'',None,[],{},7]:
   yield 'required',[key,'y'],{key:x,'y':2},True
   yield 'required',[key,'y'],{key:x},False
 for a,b,y in [(True,1,False),(False,0,False),(1,1.0,True),(1,'1',False),(None,None,True),({'a':2,'b':3},{'b':3,'a':2},True),([True],[1],False),([0,2],[2,0],False),('é','e\u0301',False),('🦊','🦊',True)]:
  for wrap in [lambda x:x,lambda x:[x],lambda x:{'k':x}]:
   l,r=wrap(a),wrap(b)
   yield 'const',l,r,y
   yield 'enum',[l,'other'],r,y
   yield 'uniqueItems',True,[l,r],not y
def bank():
 seen=set()
 for key,p,x,y in atoms():
  s={key:p}
  for mode,a,b,z in [
    ('atom',s,x,y),('neg',{'not':s},x,not y),
    ('property',{'properties':{'q':s},'required':['q']},{'q':x},y),
    ('array',{'items':s},[x],y),('exclusive',{'oneOf':[{},s]},x,not y),
    ('and',{'allOf':[{},s]},x,y)]:
   # Preserve insertion order for object equality tests.
   h=json.dumps([a,b],ensure_ascii=True,separators=(',',':'))
   if h in seen:continue
   seen.add(h)
   yield [a,b],key,mode,z
def inputs():
 # No expected value or target result serialized to acquisition.
 rows=list(bank())
 Path('inputs.json').write_bytes((json.dumps([x for x,k,m,z in rows],separators=(',',':'))+'\n').encode())
 print('queries',len(rows))
if __name__=='__main__':inputs()
