from execute import *
def check(stage):
 for k,v in read(stage+'.lock').items():assert sha(k)==v,k
def files():
 return [*map(Path,'install.py execute.py adapter.mjs infer.py choose.py produce.py freeze.py grade.py ref.py PLAN.md inputs.json pred.json calls.json model.json outside.json draft7.json sealed.json'.split()),*sorted(Path('modules').glob('*/package-lock.json')),*sorted(Path('wheels').glob('*.whl'))]
if __name__=='__main__':
 stage=sys.argv[1];assert not Path(stage+'.lock').exists()
 if stage=='design':
  assert len(list(Path('smoke').glob('*.txt')))==27 and not Path('blind').exists()
  paths=files()+[Path('certify.py'),Path('cert.json')]
 else:
  assert stage=='outputs';check('design')
  paths=[Path('design.lock'),*sorted(Path('blind').glob('*.txt'))]
  assert len(paths)==57
  lines=isolated(py,{'wheels':Path('wheels'),'inputs.json':Path('inputs.json'),'ref.py':Path('ref.py')},'python -m pip install --no-index --target=/tmp/p wheels/*.whl >&2; PYTHONPATH=/tmp/p python ref.py','ref.log').splitlines()
  assert len(lines)==2 and all(len(l)==len(read('inputs.json')) for l in lines)
  save('references.json',lines);paths.append(Path('references.json'))
 save(stage+'.lock',{p.as_posix():sha(p) for p in paths})
 print(stage,sha(stage+'.lock'))
