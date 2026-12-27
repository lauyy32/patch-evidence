from audit import *
import tarfile,collections
C=H/'cold'
def binaries(p):
 with tarfile.open(p) as t:return {e.name:sha(t.extractfile(e).read()) for e in t if e.isfile()}
def diff(x,y):
 return {'old_only':len(x.keys()-y.keys()),'new_only':len(y.keys()-x.keys()),'changed':sum(x[k]!=y[k] for k in x.keys()&y.keys())}
def main(controls):
 bank=obj(R/'data/bank.json')
 orders=obj(R/'results/orders.json')
 labels=obj(R/'results/labels.json')
 out={'binary':{},'control':{},'candidate':{},'stable':{},'main':{},'differences':[]}
 assert obj(C/'data/index.json')==obj(R/'data/index.json')
 assert obj(C/'data/vault.json')==obj(R/'data/vault.json')
 for i in range(10):
  paths=R/'archive',C/'archive'
  out['binary'][i]=diff(*(binaries(p/f'bin{i}.tar.gz') for p in paths))
  x,y=(traces(p/f'control{i}.gz') for p in paths)
  out['control'][i]=diff(x,y)
  if controls:continue
  a,b=(traces(p/f'blind{i}.gz') for p in paths)
  out['candidate'][i]=diff(a,b)
  clean=collections.Counter()
  for t in obj(R/'data/batches.json')[i]:
   ref={tuple(k):get(t,'fix',k,x) for k in bank[t]}
   ref2={tuple(k):get(t,'fix',k,y) for k in bank[t]}
   for arm in obj(R/'data/index.json')[t]['arms']:
    old={k:get(t,arm,k,a) for k in ref}
    new={k:get(t,arm,k,b) for k in ref}
    for k in ref:
     if old[k]==new[k]:clean['same_stable' if old[k] else 'both_missing']+=1
     else:clean['stable_difference' if old[k] and new[k] else 'status_changed']+=1
    for method in ['Pair','Diff','Diverse','Amplify','NoPrefix','Local','Uniform','Fresh','Ceiling']:
     limit=min(6,sum(m==0 for u,m in ref))+12
     seq=list(ref) if method=='Ceiling' else [tuple(k) for k in orders[arm][method][:limit]]
     for tag,rr,cc in [('original',ref,old),('repeat',ref2,new)]:
      ok=[k for k in seq if reject(rr[k],cc[k])]
      if tag=='original':oldflag=bool(ok)
      elif oldflag!=bool(ok):out['differences'].append([t,arm,method,oldflag,bool(ok)])
      r=out['main'].setdefault(tag+'-'+method,collections.Counter())
      flag='FP' if labels[arm] else 'TP'
      r[flag]+=int(bool(ok));r['hit_'+flag]+=int(any(cc[k][0] for k in ok))
      r['slots']+=len(seq);r['usable']+=sum(bool(cc[k]) for k in seq)
  out['stable'][i]=clean
  del a,b
 out['bank_identical']=obj(C/'data/rebuilt-bank.json')==bank
 out['dev_identical']=(C/'results/development.csv').read_bytes()==(R/'results/development.csv').read_bytes()
 for k in ['binary','control','candidate','stable']:
  print(k,dict(sum((collections.Counter(r) for r in out[k].values()),collections.Counter())))
 print(out['bank_identical'],out['dev_identical'],len(out['differences']))
 print({k:v for k,v in out['main'].items() if k.split('-')[1] in ['Pair','Diff','Diverse']})
 (H/('control-check.json' if controls else 'repeat-check.json')).write_text(json.dumps(out,indent=2))
if __name__=='__main__':main('controls' in sys.argv)
