"""After reveal, separate evidence of a missing source change from agreement with every cue."""
import grade,gzip,csv
from collections import Counter
def run():
 with gzip.open('predictions.csv.gz','rt',encoding='utf8') as f:p=list(csv.DictReader(f))
 a=[s[0] for s in open('answers.txt').read().splitlines()]
 y={(r['key'],r['uid']):r['answer'] for r in grade.read('other_answers.csv')}
 stats=[]
 for dataset,rows in [('first',zip(p,a)),('external',[(r,y[r['key'],r['uid']]) for r in grade.read('other_pred.csv')])]:
  g=Counter()
  for r,target in rows:
   if target not in ('0','1'):continue
   status='abstain' if not int(r['applicable']) else 'missing' if int(r['missing']) else 'matched'
   for m,b in [('select','peer'),('joint','gold'),('blind','vote'),('full','freq')]:
    ans=int(target)
    yes=int(float(r[m])>=.5);base=int(float(r[b])>=.5)
    g[m,b,status,ans,base,yes]+=1
  for m,b,s in sorted({k[:3] for k in g}):
   z=Counter()
   for (u,v,w,t,old,new),n in g.items():
    if (u,v,w)!=(m,b,s):continue
    z['n']+=n;z['passed']+=n*t
    if old!=new:z['win' if new==t else 'loss']+=n
   stats.append(dict(dataset=dataset,method=m,base=b,condition=s,n=z['n'],passed=z['passed'],win=z['win'],loss=z['loss'],net=z['win']-z['loss']))
 grade.write('reason.csv',stats)
if __name__=='__main__':run()
