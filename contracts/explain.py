"""Explain a zero-based generated input and independently check minimum witness sizes."""
from grade import *
from produce import bank
def prove(i,x,model):
 (s,v),k,mode,y=x
 m,a,z=unwrap(s,v)
 assert m==mode and k in a
 expected=y^(m in ('neg','exclusive'))
 assert eval_schema(model,s,v)==y
 reject=[e for h,e in model[k]['rules'] if atom(k,a[k],z,h)!=expected]
 cert=minimum(reject)
 # A smaller cover exists iff one with size len(cert)-1 exists (by padding).
 assert all(set(cert).intersection(r) for r in reject)
 assert not any(all(set(c).intersection(r) for r in reject) for c in itertools.combinations(sorted(set(itertools.chain(*reject))),len(cert)-1))
 return cert
if __name__=='__main__':
 model=read(root/'model.json');cases=list(bank())
 if sys.argv[1]=='check':
  c=[prove(i,x,model) for i,x in enumerate(cases)]
  assert hashlib.sha256((json.dumps(c,separators=(',',':'))+'\n').encode()).hexdigest()==read(root/'design.lock')['cert.json']
  print('minimum certificates verified',Counter(map(len,c)))
 else:
  i=int(sys.argv[1]);assert 0<=i<len(cases)
  examples={q:({k:p},x,y) for k,p,x,y,q in read(root/'anchors.json')}
  examples.update(decimal=({'multipleOf':0.1},0.3,True),presence=({'required':['k']},{'k':None},True))
  cert=prove(i,cases[i],model)
  print(json.dumps(dict(index=i,case=cases[i],evidence={q:examples[q] for q in cert},release={k:x[i] for k,x in read(root/'matrix.json').items()}),indent=2))
