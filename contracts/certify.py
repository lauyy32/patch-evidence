"""Counterexample certificate: smallest anchor set eliminating all rules predicting the target's opposite."""
from choose import *
def minimum(misses):
 # Exact hitting set by branch and bound on the shortest uncovered list.
 if not misses:return ()
 todo=sorted(set(tuple(sorted(v)) for v in misses),key=lambda x:(len(x),x))
 assert todo[0]
 best=None
 def search(left,prefix):
  nonlocal best
  if not left:
   if best is None or len(prefix)<len(best):best=prefix
   return
  if best is not None and len(prefix)+1>=len(best):return
  for a in left[0]:
   search([r for r in left if a not in r],prefix+(a,))
 search(todo,())
 assert best and all(set(best).intersection(m) for m in todo)
 return best
def generate():
 model=train()
 cert=[];memo={}
 for (s,x),(k,m,y,_,reject) in zip(read('inputs.json'),read('pred.json')):
  mode,a,z=unwrap(s,x)
  assert mode==m and list(a)==[k]
  opposite=[(h,e) for h,e in model[k]['rules'] if atom(k,a[k],z,h)!=bool(y^(m in ('neg','exclusive')))]
  assert sorted(k+':'+'.'.join(h) for h,e in opposite)==reject
  key=tuple(reject)
  if key not in memo:memo[key]=minimum([e for h,e in opposite])
  cert.append(memo[key])
 save('cert.json',cert);print(Counter(map(len,cert)))
if __name__=='__main__':generate()
