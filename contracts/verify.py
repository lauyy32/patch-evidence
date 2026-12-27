"""Public grade replay. Only standard library, no target code executed."""
import tempfile,os,base64,gzip,io
from grade import *
from panels import panel
def decode(p):return gzip.decompress(base64.b64decode((root/p).read_bytes()))
def readrows(name):
 with (root/(name+'.csv')).open(encoding='utf8') as f:return list(csv.DictReader(f))
def verify():
 assert __debug__
 design=read(root/'design.lock');outputs=read(root/'outputs.lock');follow=read(root/'follow.lock')
 for lock in (design,outputs,follow):
  for k,h in lock.items():
   if (root/k).is_file():assert sha(root/k)==h,k
 for k,v in json.loads(decode('dependencies.json.gz.b64')).items():
  assert hashlib.sha256(v.encode()).hexdigest()==design['modules/'+k+'/package-lock.json']
 raw=list(csv.DictReader(io.StringIO(decode('follow.csv.gz.b64').decode())))
 write('forecasts',[{k:v for k,v in r.items() if k!='gold'} for r in raw])
 assert sha('forecasts.csv')==follow['forecasts.csv'] and len(raw)==3662
 for d in ('all','new'):
  part=[r for r in raw if d=='all' or r['new']=='1']
  print('follow',d,len(part),[(m,sum(r[m]==r['gold'] for r in part),sum(r[m] not in ('?',r['gold']) for r in part)) for m in ['plain','scope','partial']])
 rows=readrows('external');assert len(rows)==1402
 for r in rows:assert len(r['outputs'])==len(readrows('sources')) and vote(r['outputs'])==r['vote']
 unbit={'?':None,'0':False,'1':True}
 # Rebuild the developer case projection preserving original example identifiers.
 cases={}
 for k,p,x,y,q in read(root/'anchors.json'):
  seq,j=map(int,q.split('.'))
  a=cases.setdefault(seq,dict(seq=seq,case={'schema':{k:p},'tests':[]}))
  assert j==len(a['case']['tests'])
  a['case']['tests'].append(dict(instance=x,valid=y))
 Path('draft7.json').write_bytes(b''.join((json.dumps(c)+'\n').encode() for c in cases.values()))
 from produce import inputs
 inputs();save('model.json',train())
 # select first computes all target orders; the official projection is checked separately below.
 Path('sealed.json').write_bytes(b'')
 import contextlib
 with contextlib.redirect_stdout(io.StringIO()):select();generate()
 save('outside.json',[[int(r['seq']),int(r['j']),unbit[r['learn']],unbit[r['basic']],bool(int(r['seen']))] for r in rows])
 for k in ('inputs','model','calls','pred','cert','outside'):
  assert sha(k+'.json')==design[k+'.json'],k
 for k in ('matrix','references'):save(k+'.json',read(root/(k+'.json')))
 for n,bits in read('matrix.json').items():
  for direction in ('forward','reverse'):
   assert hashlib.sha256((bits+'\n').encode()).hexdigest()==outputs['blind/'+n+'-'+direction+'.txt']
 score();panel()
 for n in ['semantic','paired','ranked','transitions','budget','panels']:
  assert sha(n+'.csv')==sha(root/(n+'.csv')),n
 fresh=[r for r in rows if r['seen']=='0' and r['learn']!='?']
 print('outside',len(fresh),'correct',sum(r['learn']==r['gold'] for r in fresh))
 print('PASS: 56 raw output digests, predictions, certificates, 28 release scores, paired contrasts, panels')
if __name__=='__main__':
 prev=Path.cwd()
 with tempfile.TemporaryDirectory() as tmp:
  try:os.chdir(tmp);verify()
  finally:os.chdir(prev)
