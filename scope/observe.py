"""Three access-separated passes. Plan sees no evaluation candidate."""
import sys,json,csv,re
from concurrent.futures import ProcessPoolExecutor
from partition import P,h,dump,load
from recover import donors,infer,features,read_patch
from explicit import derive,check
from contrast import prepare,contrast
import bindcheck
def cohort(group):
 return [r for r in csv.DictReader(open('cohort.csv',encoding='utf8')) if r['group']==group and r['repo'] not in {'pycqa/bandit','gallopsled/pwntools','open-policy-agent/opa'}]
def digest(x):
 return h(json.dumps(x,sort_keys=True,separators=(',',':')))
def part(task):
 stage,r=task;root=P(r['group']);k=r['key']
 q=load(root/'queries'/k)
 raw=q['issue'];q['issue']=re.split(r'(?i)(?:Requirements|New interfaces introduced):',raw)[0].replace('\\n','\n')
 obs=donors(q)
 reference=read_patch(load(root/'reference'/k))
 extra=prepare(q,obs,reference)
 independent=prepare(q,obs,dict(facts=set()))
 binding=bindcheck.derive(q['issue'],list(q['donors'].values())) if r['language'].lower()=='python' else []
 plan=dict(rules=infer(q,obs),appendix=derive(raw),source=digest(q),contrast=digest(list(extra.items())))
 plan.update(independent=digest(list(independent.items())),binding=binding)
 if stage=='plan':
  dump(root/'plans'/k,plan)
  return [k,len(obs),len(plan['rules']),sum(a[-1] for a in plan['rules']),len(plan['appendix']),digest(plan)]
 assert plan==load(root/'plans'/k)
 out={}
 clone={(frozenset(x['code']),frozenset(x['lines'])) for x in obs}
 for uid,p in load(root/'candidates'/k).items():
  assert uid==h(p) and uid not in q['donors']
  x=read_patch(p)
  fs,v,n=features(q,obs,plan['rules'],reference,x)
  e=[check(rule,p) for rule in plan['appendix']]
  fs.append([e.count('pass'),e.count('fail'),e.count('?')]);fs.append(contrast(extra,x))
  similar=int((frozenset(x['code']),frozenset(x['lines'])) in clone)
  fs.append(contrast(independent,x))
  binds=[bindcheck.check(a,p) for a in binding]
  out[uid]=[fs,v,n,similar,binds]
 dump(root/'observed'/k,out)
 return [k,len(out),digest(out)]
if __name__=='__main__':
 group,stage=sys.argv[1:]
 assert stage in ('plan','observe')
 with ProcessPoolExecutor(max_workers=4) as ex:
  rows=list(ex.map(part,[(stage,r) for r in cohort(group)]))
 with open(group+'_'+stage+'.csv','w',newline='') as f:
  w=csv.writer(f);w.writerow(('key,peers,proposed,active,appendix,sha256' if stage=='plan' else 'key,n,sha256').split(','));w.writerows(rows)
 print(group,stage,len(rows),sum(r[1] for r in rows))
