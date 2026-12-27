"""Exploratory: translate pure comparison trees in existing tests to XPath 1.0.
No repair, candidate or observed return is used to predict expected values.
"""
from predict import *
import operator,base64
ops={'LessThan':'<','LessThanOrEqual':'<=','GreaterThan':'>','GreaterThanOrEqual':'>='}
compare={'<':operator.lt,'<=':operator.le,'>':operator.gt,'>=':operator.ge}
def transform(x,m):
 if type(x)==int:
  # Boxed Number is outside the direct-argument int mutator.
  return str(x),float(x)
 if m in (7,8,9,10,11):m=0
 y={0:x,1:' '+x+' ',2:x.upper(),3:x.lower(),4:x+'0',5:'',6:x+x,12:x.replace(':',' : ').replace(',',', '),13:x+'\n',14:x[:-1] if x else 'x'}[m]
 assert "'" not in y
 z=y.strip(' \t\r\n')
 return "'"+y+"'",float(z) if re.fullmatch(r'-?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)',z) else math.nan
def translate(body,m):
 if m in (7,8,9,10,11):return
 env={};lines=[l.strip() for l in body.splitlines() if l.strip()]
 if len(lines)<4:return
 for l in lines[:-2]:
  lit=re.fullmatch(r'Constant (\w+) = new Constant\(("[ -~]*"|-?\d+)\);',l)
  if lit:
   if '\\' in lit[2] or "'" in lit[2]:return
   env[lit[1]]=transform(json.loads(lit[2]),m)
   continue
  z=re.fullmatch(r'CoreOperation(\w+) (\w+) = new CoreOperation\1\((\w+), (\w+)\);',l)
  if not z or z[1] not in ops or not {z[3],z[4]}<=env.keys():return
  op=ops[z[1]];a,u=env[z[3]];b,v=env[z[4]]
  env[z[2]]=('('+a+' '+op+' '+b+')',compare[op](float(u),float(v)))
 z=re.fullmatch(r'Object (\w+) = (\w+)\.computeValue\(\(EvalContext\) null\);',lines[-2])
 if not z or z[2] not in env or type(env[z[2]][1])!=bool:return
 if not re.fullmatch(r'assertEquals\((true|false), '+z[1]+r'\);',lines[-1]):return
 return env[z[2]]
def programs():
 for t,bank in read(W/'bank.json').items():
  if not t.startswith('JxPath-'):continue
  for g in [1,2]:
   f=repo/f'tests_generated_for_2.0_dataset/evosuite/JxPath/evosuite/{g}/{t}b-evosuite.{g}.tar.bz2'
   if not f.exists():continue
   with tarfile.open(f) as ar:
    for e in ar:
     if not e.name.endswith('_ESTest.java'):continue
     src=ar.extractfile(e).read().decode('utf8','replace')
     cls=re.search(r'package ([\w.]+);',src)[1]+'.'+Path(e.name).stem
     for name,body in re.findall(r'void (test\d+)\(\)\s+throws Throwable\s*\{([^{}]*)\}',src):
      for u,m in bank:
       if u.startswith('gen'+str(g)+'_') and u.split('.',1)[1]==cls+'.'+name:
        v=translate(body,m)
        if v:yield t,u,m,*v
def jaxp(expr):
 buf=io.BytesIO()
 with tarfile.open(fileobj=buf,mode='w') as t:
  taradd(t,'Standard.java',(R/'Standard.java').read_bytes())
  taradd(t,'queries','\n'.join(base64.b64encode(i.encode()).decode() for i in expr))
 return sp.check_output(cmd('java Standard.java'),input=buf.getvalue(),timeout=70).decode().splitlines()
def run():
 items=list(programs())
 answers=jaxp([x for t,u,m,x,y in items])
 assert len(items)==len(answers)>0
 out=[];cache={}
 for (t,u,m,x,y),q in zip(items,answers):
  assert q==str(y).lower()
  if t not in cache:cache[t]=traces(t,'control')[0]|traces(t,'blind')[0]
  for a,g in cache[t].items():
   v=g.get((u,m));b=v[3].get('0.computeValue','') if v else ''
   out.append(dict(task=t,seed=u,mode=m,expr_json=json.dumps(x),arm=a,expected=int(y),jaxp=q,
                   observed=b,agrees=int(b=='B'+str(int(y))) if b in ('B0','B1') else '',status=v[0] if v else ''))
 write(O/'standard.csv',out)
 print(len(items),'positions',len(out),'observations',collections.Counter((r['arm'] if len(r['arm'])<5 else 'arm',r['agrees']) for r in out))
if __name__=='__main__':run()
