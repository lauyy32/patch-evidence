"""Publish indexed evidence without redistributing issue bodies or patches."""
from score import *
def main():
 verify()
 d=read(L/'inputs.json');z=read(L/'predictions.json')
 ids={r['task'] for r in csv.DictReader((R/'results'/'candidates.csv').read_text(encoding='utf8').splitlines())}
 keys=[];ds=[];refs=[]
 for i in sorted(ids):
  v=z[i];v['counts']=collections.Counter(v['counts'])
  keys.append(dict(task=i,project=v['repo'],commit=d[i]['base'],file=v['path'],candidates=len(v['candidates']),clients=v['counts']['clients'],functions=v['counts']['modified_functions'],trials=v['counts']['trials'],interpretable=v['counts']['replayed']))
  for t in v['evidence']:
   r=t['ref'];loc=r.get('origin','')
   refs.append(dict(task=i,function=t['function'],family=t['family'],source=loc,line=r['line'],kind=r['kind'],related=r.get('caller',r.get('callee',r.get('term',''))),verdicts=''.join('?' if a is None else 'T' if a else 'F' for a in t['verdict'])))
  for t in v['divergences']:
   distinct=[]
   def code(x):
    if x is None:return '?'
    if x not in distinct:distinct.append(x)
    return chr(65+distinct.index(x))
   ds.append(dict(task=i,function=t['target'],mode=t['kind'],effect=t.get('sink','return'),equivalence=''.join(map(code,t['observed']))))
 dest=R/'evidence';dest.mkdir(exist_ok=True)
 for f,values in [('modules',keys),('observations',refs),('divergences',ds)]:
  assert all(not str(a).lstrip().startswith(('=','+','@','-')) for v in values for a in v.values())
  write(dest/(f+'.csv'),values);print(f,len(values))
if __name__=='__main__':main()
