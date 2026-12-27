from corpus import *
def manifest(files):
 return {p.relative_to(R).as_posix():sha(p.read_bytes()) for p in files}
def check(stage):
 for k,v in read(R/(stage+'.lock')).items():assert sha((R/k).read_bytes())==v,k
def freeze(stage):
 ix=read(W/'index.json');assert len(ix)==50 and sum(len(r['arms']) for r in ix.values())==255
 if stage=='protocol':
  assert not list(A.glob('blind-*.gz'))
  paths=[*R.glob('*.py'),R/'Observe.java',R/'Build.java',R/'PLAN.md',*W.glob('*.json'),O/'design.csv',O/'properties.csv',O/'control-qc.json']
  paths.extend(bundle(t) for t in ix)
  paths.extend(output(t,'control') for t in ix)
 elif stage=='prediction':
  check('protocol');paths=[R/'protocol.lock',*(output(t,'blind') for t in ix)]
  paths.extend(O/x for x in ['predictions.csv','orders.json','signals.csv','confirm.json','blind-qc.json','rand.csv'])
  assert len(rows(O/'predictions.csv'))==255*54
 else:
  assert stage=='confirmation'
  check('prediction');paths=[R/'prediction.lock',*(output(t,'confirm') for t in ix)]
 path=R/(stage+'.lock');assert not path.exists()
 save(path,manifest(paths));print(stage,sha(path.read_bytes()))
if __name__=='__main__':freeze(sys.argv[1])
