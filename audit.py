"""Recompute aggregate deltas from immutable decisions with floating point differences."""
from score import *
def audit():
 verify();folder=R/'results';folder.mkdir(exist_ok=True)
 def readcsv(f):
  with (L/(f+'.csv')).open(encoding='utf8') as q:return list(csv.DictReader(q))
 obs=readcsv('tasks');corrected=[];index={};aliases=read(L/'identity.json');seen=collections.defaultdict(list)
 z=read(L/'predictions.json')
 for row in readcsv('candidates'):
  i=row['task'];n=int(row['index']);m=row['system']
  assert m==sorted(aliases[i][row['sha256']])[0] and z[i]['candidates'][n]['key']==row['sha256']
  t=read(L/'results'/(m+'.json'))
  assert i in t.get('with_logs',[i]) and i not in t.get('no_logs',[]) and int(row['resolved'])==int(i in t['resolved'])
  seen[i].append(int(row['resolved']))
 for r in obs:
  for k in ['score','base']:r[k]=float(r[k])
  for k in ['half','units','active','changes','hits','misses']:r[k]=int(r[k])
  if r['scope']=='pool':
   assert mean(seen[r['task']][int(k)] for k in r['selected'].split())==r['score']
 for o in readcsv('scores'):
  ds=[r for r in obs if r['policy']==o['method'] and r['scope']==o['scope']]
  q=summarize(ds)
  assert abs(q['pp']-(q['score']-q['base']))<0.0002
  for k in ['base','score','lo','hi','changes','hits','misses']:assert float(o[k])==q[k]
  corrected.append(dict(scope=o['scope'],method=o['method'],ref=o['ref'],**q))
 write(folder/'scores.csv',corrected)
 for f in ['tasks.csv','pairs.csv','candidates.csv','counts.json','upstream.json','incomplete.json','locked.json','exclusions.json']:
  (folder/f).write_bytes((L/f).read_bytes())
 stats=collections.Counter()
 for i,y in seen.items():
  stats['tasks']+=1;v=z[i]
  for j,k in itertools.combinations(range(len(y)),2):
   diff=[t for t in v['divergences'] if t['observed'][j] is not None and t['observed'][k] is not None and t['observed'][j]!=t['observed'][k]]
   if diff:
    stats['divergent_pairs']+=1;stats['divergent_mixed']+=y[j]!=y[k]
    stats['also_adjudicated']+=bool(compare(j,k,v['evidence']))
  stats['divergent_tasks']+=bool(v['divergences'])
  stats['usable_tests']+=v['counts']['clients']>0
  for t in v['evidence']:
   stats['origin_'+(t['ref']['origin'] if not t['ref']['origin'].endswith('.py') else 'historical_test')]+=1
 save(folder/'audit.json',dict(stats))
 print(stats)
 for r in corrected:
  if r['method'] in ('evidence','route','strict','symbol'):print(*r.values())
if __name__=='__main__':audit()
