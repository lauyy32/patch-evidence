"""Post-unblinding version sensitivity. Count every 4^6 leave-project-out panel exactly."""
from grade import *
def distribution(groups):
 d=Counter({0:1})
 for group in groups:
  h=Counter()
  for v,w in d.items():
   for z in group:h[v+int(z=='1')-int(z=='0')]+=w
  d=h
 return d
def panel():
 a=read('matrix.json');truth=read('truth.json');rows=[];cache={}
 keys={n:[k for g,k in families() if g==n] for n in repos}
 for n in keys:
  for group in ['all','without_multipleOf']:
   counters=Counter()
   for i,(y,flag,p) in enumerate(zip(truth['gold'],truth['fresh'],read('pred.json'))):
    if flag!='1' or (group!='all' and p[0]=='multipleOf'):continue
    sig=tuple(''.join(a[k][i] for k in keys[g]) for g in repos if g!=n)
    if sig not in cache:cache[sig]=distribution(sig)
    dist=cache[sig];assert sum(dist.values())==4096
    old=vote([z[0] for z in sig]);last=vote([z[-1] for z in sig])
    for k in keys[n]:
     x=a[k][i]
     if x=='?':continue
     counters['valid']+=1;counters['error']+=int(x!=y)
     for method,v in [('early',old),('late',last)]:
      counters[method+'_wrong']+=int(v not in (y,'?'))
      counters[method+'_abstain']+=int(v=='?')
      counters[method+'_net']+=int(v not in ('?',x))*(1 if v==y else -1)
     for val,freq in dist.items():
      v='?' if val==0 else str(int(val>0))
      counters['mix_wrong']+=freq*int(v not in (y,'?'))
      counters['mix_abstain']+=freq*int(v=='?')
      counters['mix_net']+=freq*int(v not in ('?',x))*(1 if v==y else -1)
   rows.append(dict(repo=n,subset=group,**counters))
 write('panels',rows)
if __name__=='__main__':panel()
