"""Diagnostic only. Recover both outcomes, never infer a pass from missing failure."""
from join import *
import re
from collections import defaultdict
def parse(log):
 statuses=defaultdict(set)
 for raw in re.sub(r'\x1b\[[\d;]*m','',log or '').splitlines():
  s=raw.strip()
  m=re.match(r'^(PASSED|FAILED|ERROR) (.*?\.py::.+?)(?: - |$)',s)
  if m:status,name=m.groups()
  else:
   m=re.match(r'^(\S+\.py::.+?)\s+(PASSED|FAILED|ERROR)(?:\s|$)',s)
   if m:name,status=m.groups()
   else:
    m=re.match(r'^(test\S+) \(([^)]*)\) \.\.\. (ok|FAIL|ERROR)\s*$',s)
    if m:
     method,cl,status=m.groups();name=key(method+' ('+cl+')')
    else:
     m=re.match(r'^(ERROR|FAIL): (test\S+ \([^)]*\))$',s)
     if not m:continue
     status,name=m.groups()
  statuses[key(name)].add('P' if status in ('PASSED','ok') else 'F')
 return {k:next(iter(v)) if len(v)==1 else '?' for k,v in statuses.items()}
def key(name):
 if ' (' in name:
  test,cl=name.split(' (',1);bits=cl.rstrip(')').split('.')
  if len(bits)>1 and bits[-1]==test:bits.pop()
  return bits[-1]+'::'+test
 return name.split('.py::',1)[-1]
def run():
 out=[];totals=Counter()
 for tool in systems:
  data=load(db/('RQ2_'+tool+'_difftests.json'))
  for task,suite in data.items():
   for ix,r in enumerate(suite):
    if not r['differential_tests']:continue
    a,b=[parse(r.get(k+'_output')) for k in ['oracle','model']]
    count=Counter()
    for name in r['differential_tests']:
     k=key(name)
     state=a.get(k,'?')+b.get(k,'?')
     count[state]+=1;totals[state]+=1
    out.append(dict(tool=tool,task=task,index=ix,PF=count['PF'],FP=count['FP'],other=sum(count.values())-count['PF']-count['FP']))
  del data
 print(totals);write('directions.csv',out)
if __name__=='__main__':run()
