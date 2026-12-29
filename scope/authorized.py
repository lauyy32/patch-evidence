"""Post-reveal audit only. A second signature check cannot change the locked predictions."""
import re,ast,csv
from collections import Counter
from observe import cohort,P,load
from bindcheck import check,signatures,parse
def license(issue,r):
 # Exact example or abstract invocation in the supplied requirement, including placeholder names.
 for line in issue.splitlines():
  if re.search(r'\b(must not|should not|reject|deprecated|invalid|unsupported|TypeError)\b',line,re.I):continue
  for m in re.finditer(r'\b'+re.escape(r['name'])+r'\s*\(([^()\n]{0,250})\)',line):
   a=parse('f('+m[1]+')')
   if not a or len(a.body)!=1 or not isinstance(a.body[0],ast.Expr):continue
   x=a.body[0].value
   if not isinstance(x,ast.Call) or any(isinstance(z,ast.Starred) for z in x.args) or any(not z.arg for z in x.keywords):continue
   if len(x.args)==r['nargs'] and sorted(z.arg for z in x.keywords)==r['keywords']:return True
 return False
def narrow(issue,r,p):
 if not license(issue,r):return 'no-shape'
 if len(re.findall(r'(?m)^[+ ]\s*(?:async\s+)?def\s+'+re.escape(r['name'])+r'\s*\(',p))!=1:return 'ambiguous'
 sigs=signatures(p).get(r['name'],[])
 if len(sigs)!=1 or sigs[0] is None or sigs[0][1]!=r['dotted']:return 'receiver'
 return check(r,p)
if __name__=='__main__':
 c=Counter();examples=[]
 for row in cohort('test'):
  k=row['key'];root=P('test')
  plans=load(root/'plans'/k)['binding']
  if not plans:continue
  issue=re.split(r'(?i)(?:Requirements|New interfaces introduced):',load(root/'queries'/k)['issue'])[0].replace('\\n','\n')
  pp=load(root/'candidates'/k)
  for u,(_,_,_,_,b) in load(root/'observed'/k).items():
   for j,y in enumerate(b):
    if y=='?':continue
    r=plans[j];z=narrow(issue,r,pp[u]);c[y,z]+=1
    if y=='fail':examples.append([k,u,j,z])
 with open('narrow.csv','w',newline='') as f:
  w=csv.writer(f);w.writerow(['key','uid','rule','status']);w.writerows(examples)
 print(c)
