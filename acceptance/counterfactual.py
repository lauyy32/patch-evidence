"""Bind the two confirmed mechanisms back to the released decision records."""
from join import *
def recalc(slots,judgments,grids,syntax):
 out=[]
 for r in slots:
  topic=r['task'];k=r['tool']
  if topic not in ('sympy__sympy-23262','scikit-learn__scikit-learn-14087'):continue
  assert int(r['difftests'])>0
  if topic.startswith('sympy'):
   q=next(x for x in judgments if x['arm']==k and x['stage']=='initial')
   accepted=q['shape']=='1'
   ok=q['target']=='1'
   withdrawn=sum(int(z['fp']) for z in syntax if z['tool']==k and z['task']==topic)
   assert withdrawn==int(r['difftestsTests'])
  else:
   q=next(x for x in grids if x['arm']==k)
   assert q['rule'] in ['0','1']
   accepted=q['rule']=='1'
   ok=q['target']=='1'
   # Keep every other veto. No restoration depends on invalidating a grid test.
   withdrawn=0
  veto=r['reg']=='functionality'
  old=not veto and int(r['difftestsTests'])==0
  now=not veto and int(r['difftestsTests'])==withdrawn and accepted
  out.append(dict(task=topic,tool=k,reg=r['reg'],observed=r['difftestsTests'],withdrawn=withdrawn,newVeto=int(not accepted),
    behaviorPass=int(ok),acceptedBefore=int(old),acceptedAfter=int(now),afterIfStyleVeto=int(now and r['reg']=='none'),net=int(now==ok)-int(old==ok)))
 return out
def contrast(z):
 out=[]
 for stage in ['original','combined']:
  block=[r for r in z if r['resolved']!='dev' and (stage=='combined' or r['method']=='original')]
  for group in ['all','resolved']:
   a=[r for r in block if group=='all' or r['resolved']=='1']
   for k in ['none','strict','skip','crash','rule','viaArray','reverse','ownArray','ruleTwo']:
    out.append(dict(stage=stage,sample=group,method=k,n=len(a),target=sum(int(r['target']) for r in a),
      correct=sum(r[k]==r['target'] for r in a),falseAccept=sum(r[k]=='1' and r['target']=='0' for r in a),
      falseReject=sum(r[k]=='0' and r['target']=='1' for r in a),unknown=sum(r[k]=='?' for r in a)))
 return out
def compare(slots,judgments,grid,syntax,meta):
 methods={r['arm']:r['method'] for r in meta}
 return {'pivots.csv':recalc(slots,judgments,grid,syntax),'grid_metrics.csv':contrast([dict(r,method=methods.get(r['arm'],'dev')) for r in grid])}
if __name__=='__main__':
 for p,rows in compare(*(read(k+'.csv') for k in ['slots','judgments','grid_decisions','syntax','grid_cohort'])).items():write(p,rows)
