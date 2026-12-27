from lib import *
import subprocess as sp,random
from lock import check
def main():
 check('protocol.lock');check('prediction.lock')
 names=set(sp.check_output(['git','-C',str(R/'patch_correctness'),'ls-tree','-r','--name-only','HEAD:prapr_src_patches_2.0']).decode().splitlines())
 vault=read(W/'vault.json');labs={a:int('/'.join(v)+'/correct' in names) for a,v in vault.items()}
 save(O/'labels.json',labs)
 rs=rows(O/'predictions.csv');summary=[];per=[]
 for method,n in sorted({(r['method'],int(r['budget'])) for r in rs}):
  group=[r for r in rs if r['method']==method and int(r['budget'])==n]
  def stat(g):
   return dict(N=len(g),correct=sum(labs[r['arm']] for r in g),TP=sum(not labs[r['arm']] and int(r['reject']) for r in g),FP=sum(labs[r['arm']] and int(r['reject']) for r in g),covered=sum(int(r['covered']) for r in g),valid=sum(int(r['valid']) for r in g),slots=sum(int(r['slots']) for r in g))
  summary.append(dict(method=method,budget=n,**stat(group)))
  for p in sorted({r['task'].split('-')[0] for r in group}):per.append(dict(project=p,method=method,budget=n,**stat([r for r in group if r['task'].startswith(p+'-')])))
 write(O/'summary.csv',summary);write(O/'by-project.csv',per)
 comparisons=[];rng=random.Random(20261227)
 for n in [4,12,24]:
  g=[r for r in rs if int(r['budget'])==n]
  index={(r['arm'],r['method']):r for r in g}
  for m in ['Diff','Diverse','Fresh','NoPrefix','Amplify','Relation','Uniform']:
   tasks=collections.defaultdict(list);win=loss=0
   for a,v in vault.items():
    ours=int(index[a,'Pair']['reject']);base=int(index[a,m]['reject'])
    delta=(ours-base)*(1-2*labs[a]);tasks['-'.join(v[:2])].append(delta)
    win+=int(delta>0);loss+=int(delta<0)
   keys=sorted(tasks);values=[sum(tasks[k]) for k in keys];den=[len(tasks[k]) for k in keys]
   draws=[]
   for i in range(10000):
    sample=rng.choices(range(len(keys)),k=len(keys));draws.append(sum(values[j] for j in sample)/sum(den[j] for j in sample))
   draws.sort()
   comparisons.append(dict(budget=n,baseline=m,win=win,loss=loss,net=win-loss,rate=(win-loss)/len(vault),lo=draws[249],hi=draws[9749],macro=sum(values[i]/den[i] for i in range(len(keys)))/len(keys)))
 write(O/'comparisons.csv',comparisons)
 # Resampled random performance reflects the same visible input and confirmation budget.
 randomrows=rows(O/'random.csv');random_summary=[]
 for n in [4,12,24]:
  for j in range(30):
   g=[r for r in randomrows if int(r['budget'])==n and int(r['run'])==j]
   random_summary.append(dict(budget=n,run=j,TP=sum((1-labs[r['arm']])*int(r['reject']) for r in g),FP=sum(labs[r['arm']]*int(r['reject']) for r in g)))
 write(O/'random-summary.csv',random_summary)
 print(json.dumps(summary,indent=1))
if __name__=='__main__':main()
