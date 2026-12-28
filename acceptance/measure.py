from join import *
from collections import defaultdict
def tab(slots,trace,pol):
 def key(r):return r['tool'],r['task']
 idx={key(r):r for r in slots};assert len(idx)==len(slots)
 fs=defaultdict(set);sig=defaultdict(Counter)
 assert len({(*key(r),r['index']) for r in trace})==len(trace)==len(pol)
 for x,y in zip(trace,pol):
  k=key(x)
  assert key(y)==k and x['index']==y['index']
  assert sum(int(y[f]) for f in ['PF','FP','other'])==int(x['n'])
  fs[k].add(x['source']);sig[k].update({f:int(y[f]) for f in ['PF','FP','other']})
  sig[k]['files']+=1
 audit=[];groups=[];perf=[]
 for k,r in idx.items():
  n=sig[k]
  assert len(fs[k])==max(0,int(r['difftestsUnique']))
  assert n['files']==max(0,int(r['difftestsHits']))
  assert n['PF']+n['FP']+n['other']==max(0,int(r['difftestsTests']))
  if n['files']:
   audit.append(dict(tool=k[0],task=k[1],review=r['label'],reg=r['reg'],files=n['files'],unique=len(fs[k]),PF=n['PF'],FP=n['FP'],unresolved=n['other']))
 def hard(r):return r['reg']=='functionality'
 def hit(r):return int(r['difftestsHits'])>0
 def subset(a):return [r for r in a if r['patch'] and int(r['difftests'])>0]
 for tool in ['all',*systems]:
  a=[r for r in slots if tool=='all' or r['tool']==tool]
  b=[r for r in a if r['patch']]
  d=subset(b)
  groups.append(dict(tool=tool,resolved=len(a),patches=len(b),tasks=len({r['task'] for r in b}),projects=len({r['project'] for r in b}),
   unique=len({(r['task'],r['patch']) for r in b}),functional=sum(map(hard,b)),convention=sum(r['reg']=='coding_conventions' for r in b),
   withDiffRun=len(d),hits=sum(map(hit,d)),both=sum(hard(r) and hit(r) for r in d),
   incremental=sum(hit(r) and not hard(r) for r in d),reviewed=sum(r['label']!='unreviewed' for r in b)))
 d=subset(slots)
 variants=['difftests','qwen100','deepseek100']
 arms={'regression':lambda r:False,'hardDiff':hit,'twoFiles':lambda r:len(fs[key(r)])>=2,
   'referencePassOnly':lambda r:sig[key(r)]['PF']>0,
   'referencePassOrUnknown':lambda r:sig[key(r)]['PF']+sig[key(r)]['other']>0}
 for label,block in [('primary',d),('common',[r for r in d if all(int(r[f])>0 for f in variants)])]:
  if label=='common':
   arms['twoGenerators']=lambda r:sum(int(r[f+'Hits'])>0 for f in variants)>=2
  for name,test in arms.items():
   def reject(r):return hard(r) or test(r)
   yes=[r for r in block if r['label'].startswith('correct_')]
   no=[r for r in block if r['label'].startswith('incorrect_')]
   u=[r for r in block if r['label']=='uncertain']
   perf.append(dict(sample=label,method=name,n=len(block),denied=sum(reject(r) for r in block),
    knownBad=len(no),caught=sum(reject(r) for r in no),knownGood=len(yes),overruled=sum(reject(r) for r in yes),
    undecided=len(u),deniedUncertain=sum(reject(r) for r in u),unreviewed=len(block)-len(yes)-len(no)-len(u)))
 return {'flow.csv':groups,'policies.csv':perf,'audit.csv':audit}
def history(repo):
 out=[]
 for phase,folder in [(13,'amplification'),(14,'relations')]:
  p=repo/folder/'results'
  rows=read(p/'decisions.csv')
  if phase==14:cov={r['arm']:r for r in read(p/'coverage.csv')}
  for r in rows:r['whole']=int(r['all'] if phase==13 else cov[r['arm']]['full_direct'])
  for arm in ['Diff','Diverse','whole']:
   sample=[r for r in rows if r['whole']] if arm=='whole' else [r for r in rows if r[arm][2]=='1']
   out.append(dict(round=phase,arm=arm,n=len(rows),good=sum(int(r['correct']) for r in rows),deny=len(sample),falseReject=sum(int(r['correct']) for r in sample)))
 std=read(p/'standard.csv')
 ref={(r['task'],r['seed'],r['mode']):r for r in std if r['arm']=='fix'}
 change=[]
 for r in rows:
  obs=[x for x in std if x['arm']==r['arm']]
  if not obs:continue
  before=after=0
  for x in obs:
   y=ref[x['task'],x['seed'],x['mode']]
   assert x['expected']==y['expected'] and x['jaxp']==('true' if x['expected']=='1' else 'false')
   before+=x['observed']!=y['observed']
   after+=x['observed']!='B'+x['expected']
  total=int(cov[r['arm']]['direct'])
  assert before<=total and bool(total)==bool(r['whole'])
  change.append(dict(task=r['task'],arm=r['arm'],correct=r['correct'],inputs=len(obs),before=before,after=after,other=total-before,
   initial=int(total>0),revised=int(total-before+after>0)))
 return {'history.csv':out,'xpath.csv':change}
if __name__=='__main__':
 for p,rows in {**tab(*[read(q+'.csv') for q in ['slots','trace','directions']]),**history(Path('../patch-evidence'))}.items():write(p,rows)
