"""Post hoc log screen. A traceback anywhere in the matching file is only a lead."""
from polarity import *
def scan():
 output=[]
 for tool in systems:
  data=load(db/('RQ2_'+tool+'_difftests.json'))
  for task,suite in data.items():
   for i,r in enumerate(suite):
    if not r['differential_tests']:continue
    a,b=r.get('oracle_output',''),r.get('model_output','')
    if not (a and b):continue
    if 'SyntaxError:' not in a or 'SyntaxError:' in b:continue
    statuses=[parse(a),parse(b)]
    fp=[n for n in r['differential_tests'] if [s.get(key(n)) for s in statuses]==['F','P']]
    output.append(dict(tool=tool,task=task,index=i,fp=len(fp),emptyTuple=int('return (,)' in a),log=h(a.encode())))
  del data
 write('syntax.csv',output)
 print(len(output),Counter(r['task'] for r in output))
if __name__=='__main__':scan()
