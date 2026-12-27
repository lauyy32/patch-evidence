from evidence import *
def orders(t,f,b):
 ok={k for k,v in f.items() if v[0]=='ok' and (k[0],0) in f and f[k[0],0][0]=='ok'}
 def delta(k):return bool(gap(f[k],b.get(k)))
 def code(k):return sha(t+str(k))
 def obs(k):return tuple(sorted(f[k][1]))
 seeds=[k for k in ok if k[1]==0]
 priority=lambda k:(-delta(k),-bool(weak(f[k],b.get(k))),-bool(f[k][1]),code(k))
 # 6 shared observations with preference for seeds that admit amplifications
 counts=collections.Counter(u for u,m in ok if m)
 initial=sorted([k for k in seeds if k[0].startswith('gen1')],key=lambda k:(-delta(k),-bool(weak(f[k],b.get(k))),-bool(counts[k[0]]),-bool(f[k][1]),code(k)))[:6]
 initial+=(sorted(set(seeds)-set(initial),key=priority))[:6-len(initial)]
 more=sorted(set(ok)-set(initial),key=code)
 return initial,more
def rank(t,f,b,initial,more,prefix):
 # prefix is a read-only view restricted to initial candidate executions
 assert not set(prefix)-set(initial)
 anchors={u for u,_ in initial}
 def q(k):return sha(t+str(k))
 def delta(k):return bool(gap(f[k],b.get(k)))
 def visible(k):return bool(f[k][1])
 def sig(k):return tuple(sorted(f[k][1]))
 def unique(seq,fn):
  seen=set();first=[];rest=[]
  for k in seq:
   v=fn(k)
   if v in seen:rest.append(k)
   else:seen.add(v);first.append(k)
  return first+rest
 direct=sorted(more,key=lambda k:(-delta(k),-visible(k),q(k)))
 diverse=unique(direct,lambda k:(sig(k),tuple(sorted(f[k][1].items()))))
 extra=sorted(more,key=lambda k:(k[1]!=0,not k[0].startswith('gen2'),-delta(k),-visible(k),q(k)))
 def features(k,adaptive=True):
  u,m=k;s=u,0;start=f[s];present=f[k];c=prefix.get(s) if adaptive else None
  weak0=set(weak(start,c));vanished=set(start[1])-set(c[1]) if c else set()
  overlap=set(start[1])&set(present[1])
  scaled= m in range(4,10) and any(fit(f,u,x) and linear(start[1][x],present[1][x],m) for x in overlap)
  diverged=delta(k) and not delta(s)
  # An anchor may be observationally equal yet have distinct behavior in a new context.
  return (int(bool(weak0 & overlap) and scaled),int(bool((weak0|vanished)&overlap)),int(delta(k)),int(diverged),int(bool(c and c[2] and overlap)),int(scaled),int(bool(overlap)),int(bool(m)),int(visible(k)))
 def policy(adaptive):
  # Spread equal-priority followups over distinct observed behaviors before repeating.
  parts=collections.defaultdict(list)
  for k in more:parts[features(k,adaptive)].append(k)
  out=[]
  for key in sorted(parts,reverse=True):
   seq=sorted(parts[key],key=q)
   out+=unique(seq,lambda k:(k[0],sig(k),tuple(sorted(f[k][1].items()))))
  return out
 return dict(Amplify=policy(True),NoPrefix=policy(False),Diff=direct,Diverse=diverse,Fresh=extra,Uniform=more,Local=sorted(more,key=lambda k:(k[0] not in anchors,k[1] not in (1,10,11,15,16,19,20),q(k))))
def main():
 c=corpus('control');bank={};out=[]
 for t in read(W/'index.json'):
  group=c.get(t,{});f=group.get('fix',{});b=group.get('bug',{})
  head,tail=orders(t,f,b)
  bank[t]=head+tail
  out.append(dict(task=t,initial=len(head),extra=len(tail),seeds=sum(k[1]==0 for k in bank[t]),divergences=sum(bool(gap(f[k],b.get(k))) for k in bank[t]),amplified=sum(bool(k[1]) and bool(gap(f[k],b.get(k))) and not gap(f[k[0],0],b.get((k[0],0))) for k in bank[t])))
 write(O/'design.csv',out);save(W/'bank.json',bank)
 print(len(bank),sum(len(k) for k in bank.values()),{k:sum(bool(z[k]) for z in out) for k in out[0]})
 print('pairs',sum(len(v)*len(read(W/'index.json')[t]['arms']) for t,v in bank.items()))
if __name__=='__main__':main()
