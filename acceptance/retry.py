"""Post hoc transport sensitivity. Only normalize missing line breaks in the two failed patches."""
from extension import *
if __name__=='__main__':
 first=load(Path('extended.json'));files,_=collection()
 files['worker.py']=Path('validate_worker.py').read_bytes()
 ret={}
 for k,v in patches():
  if first[k]['status']!='apply':continue
  delim=' b/sympy/utilities/lambdify.py--- a/'
  if delim in v:
   v=v.replace(delim,delim.replace('---','\n---'),1);reason='header'
  else:
   assert not v.endswith('\n')
   v+='\n';reason='final newline'
  assert ''.join(v.splitlines())==''.join(dict(patches())[k].splitlines())
  code=apply(files,v)
  answers=[execute(code,d)[0] for d in (1,-1)]
  ret[k]=dict(status='ok' if answers[0]==answers[1] else 'unstable',reason=reason,patch=h(v.encode()),out=answers)
  print(k,ret[k]['status'],answers[0]['later'],flush=True)
 Path('retried.json').write_bytes((json.dumps(ret,sort_keys=True,separators=(',',':'))+'\n').encode())
