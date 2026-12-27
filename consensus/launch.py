from lib import *
def run(inputs,names,where):
 data=dict(names=names,inputs=inputs)
 text=isolated(node,{'node_modules':Path('node_modules'),'data':txt(data).encode(),'driver.mjs':Path('driver.mjs')},'node driver.mjs',where+'.log')
 out=json.loads(text.rsplit('RESULT ',1)[-1]);save(where+'.json',out)
 return out
if __name__=='__main__':
 if sys.argv[1]=='smoke':
  probes={'markdown':['hi','**A**'],'grapheme':['ab','a\u0308'],'toml':['x = 1','bad?'],'week':['2023-01-01','2024-01-02'],'uri':[['/{x}',{'x':'hi'}],['{?foo}',{'foo':3}]],'semver':[['1.0.0','2.0.0'],['1.0.0','1.0.0-beta.1']]}
  print(txt(run(probes,refs,'smoke')))
 else:
  check('pilot');a=read('cases.json')
  for seq in ('forward','reverse'):
   data={k:[r['x'] for r in v][::1 if seq=='forward' else -1] for k,v in a.items()}
   out=run(data,refs,seq)
   for k,ns in refs.items():
    for n in ns:assert len(out[n])==len(data[k]),n
   print(seq,len(out))
