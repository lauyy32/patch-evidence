from join import *
from shape import infer,probes
def score(first,retry,results,ex):
 labels={r['arm']:r['resolved'] for r in results}
 assert {k for k in first if k not in systems+['developer','base']}==set(labels)
 assert {k for k,v in first.items() if v['status']=='apply'}==set(retry)
 rules=[r for r in infer(ex['seeds']) if r['factory']=='lambdify' and r['argument']==1]
 assert rules==ex['rules']
 trees=list(probes(rules))
 assert len(trees)==20 and len({json.dumps(t) for t in trees})==20
 expected=[['ok',t] for t in trees]
 out=[];total=[]
 for mode,data in [('initial',first),('transport',{**first,**retry})]:
  valid={k:v['out'][0] for k,v in data.items() if v['status']=='ok'}
  assert all(data[k]['out'][0]==data[k]['out'][1] for k in valid)
  answers={k:[s[str(i)] for i in range(len(trees))] for k,s in valid.items()}
  dev=answers['developer']
  def majority(k,group):
   voters=[z for z in group if z!=k]
   diffs=unknown=0
   for i,y in enumerate(answers[k]):
    votes=[answers[z][i] for z in voters]
    chosen=next((x for x in votes if votes.count(x)*2>len(votes)),None)
    if chosen is None:unknown+=1
    elif chosen!=y:diffs+=1
   return '0' if diffs else '?' if unknown else '1'
  both=[k for k in labels if k in valid]
  for k in [*systems,*both]:
   s=valid[k];obs=answers[k]
   def match(ref,skip=False):
    return str(int(all(x==y for x,y in zip(obs,ref) if not skip or y[0]=='ok')))
   pool=systems if k in systems else both
   out.append(dict(stage=mode,arm=k,sample='dev' if k in systems else 'extra',resolved=labels.get(k,'1'),
    prior=s['prior'],issue=s['issue'],later=s['later'],empty=s['empty'],
    target=str(int(all(s[m] is True for m in ['prior','issue','later']))),
    noCheck='1',equal=match(dev),skipException=match(dev,True),vote=majority(k,pool),
    voteResolved=majority(k,[z for z in pool if labels.get(z,'1')=='1']),shape=match(expected),
    flat=str(int(all(x==y for t,x,y in zip(trees,obs,expected) if not any(t[1]))))))
  for group in ['dev','extra','resolved']:
   a=[r for r in out if r['stage']==mode and (r['sample']==group or group=='resolved' and r['sample']=='extra' and r['resolved']=='1')]
   for name in ['noCheck','equal','skipException','vote','voteResolved','shape','flat']:
    total.append(dict(stage=mode,sample=group,method=name,n=len(a),pass3=sum(r['target']=='1' for r in a),
      correct=sum(r[name]==r['target'] for r in a),falseAccept=sum(r[name]=='1' and r['target']=='0' for r in a),
      falseReject=sum(r[name]=='0' and r['target']=='1' for r in a),unknown=sum(r[name]=='?' for r in a)))
 return {'judgments.csv':out,'comparisons.csv':total}
if __name__=='__main__':
 for p,data in score(load(Path('extended.json')),load(Path('retried.json')),read('results.csv'),load(Path('rules.json'))).items():write(p,data)
