"""Python 3.9+ offline reconstruction. Run in the project tree with assertions enabled."""
import gzip,base64,os,tempfile,io
from join import *
from measure import tab,history
from decide import score
from fold import report
from grids import summary
here=Path(__file__).resolve().parent
def unpack(name):
 b=gzip.decompress(base64.b64decode(Path(name+'.csv.gz.b64').read_bytes()))
 return list(csv.DictReader(io.StringIO(b.decode())))
def same(p,rows):
 with tempfile.TemporaryDirectory() as d:
  file=Path(d)/p;write(file,rows)
  assert file.read_bytes()==Path(p).read_bytes(),p
def run(repo):
 if not __debug__:raise RuntimeError('Enable assertions')
 for p,digest in load(Path('outcomes.lock')).items():assert h(Path(p).read_bytes())==digest,p
 for p,digest in load(Path('extension.lock')).items():assert h(Path(p).read_bytes())==digest,p
 lock=load(Path('grid.lock'))
 for p,digest in lock['hashes'].items():
  if Path(p).is_file():assert h(Path(p).read_bytes())==digest,p
 assert h(Path('grid_cohort.csv').read_bytes())==lock['cohort']
 slots,trace,pol=[unpack(k) for k in ('slots','trace','directions')]
 assert len(slots)==877 and sum(not r['patch'] for r in slots)==1
 for p,rows in {**tab(slots,trace,pol),**history(repo)}.items():same(p,rows)
 # Verify that every removed difference on the fourteenth round is a direct recorded veto.
 examples=read(repo/'relations/results/examples.csv')
 std=read(repo/'relations/results/standard.csv')
 def key(r):return r['task'],r['seed'],r['mode']
 ref={key(r):r['observed'] for r in std if r['arm']=='fix'}
 actual={(r['arm'],key(r)) for r in examples if r['kind']=='direct'}
 assert all((r['arm'],key(r)) in actual for r in std if r['arm'].startswith('v') and r['observed']!=ref[key(r)])
 sig={(r['tool'],r['task'],r['index']):int(r['FP']) for r in pol}
 hits=read('syntax.csv')
 assert len(hits)==5 and sum(int(r['fp']) for r in hits)==7
 assert all(r['emptyTuple']=='1' and int(r['fp'])==sig[r['tool'],r['task'],r['index']] for r in hits)
 dev=read('replay.csv')
 assert len(dev)==400
 x={(r['arm'],r['direction'],r['probe']):r['answer'] for r in dev}
 assert len(x)==400 and all(x[k,'1',i]==x[k,'-1',i] for k,_,i in x)
 ext=load(Path('extended.json'));retry=load(Path('retried.json'))
 assert {r['arm'] for r in read('cohort.csv')}==set(ext)
 for r in dev:
  assert int(r['match'])==int(json.loads(r['answer'])==['ok',json.loads(r['tree'])])
  if r['backend']=='default':assert json.loads(r['answer'])==ext[r['arm']]['out'][0][r['probe']]
 for p,rs in score(ext,retry,read('results.csv'),load(Path('rules.json'))).items():same(p,rs)
 f=load(Path('folds.json'))
 assert all(x['scores']==y['scores'] for x,y in zip(f['OpenHands'][0],f['LearnByInteract'][0]))
 same('fold_summary.csv',report(f))
 g=load(Path('gridruns.json'))
 assert set(g)=={'base','developer',*systems}|{r['arm'] for r in read('grid_cohort.csv') if r['method'] in ('original','linebreak','recount')}
 same('grid_decisions.csv',summary(g,lock['contract'],read('grid_labels.csv')))
 from counterfactual import compare
 from extract import apply
 rule=next(r for r in lock['contract'] if r['prop']=='l1_ratio_')
 assert apply(rule,{'refit':True},[0,1],[[1,0]],[0])=='?'
 assert apply(rule,{'refit':False},[0,1],[[1,1]],[0])=='?'
 # Label sensitivity: score each candidate against its own actual fold winners as well.
 for r in read('grid_decisions.csv'):
  hidden=g[r['arm']][0][3::2]
  assert len(hidden)==4
  passed=0
  for i,z in enumerate(hidden):
   if 'error' not in z:
    assert z['scores']==g['developer'][0][4+2*i]['scores']
    passed+=int(apply(rule,{'refit':False},z['grid'],z['scores'],z['obs']) is True)
  assert passed==int(r['passHidden'])
 for p,rs in compare(slots,read('judgments.csv'),read('grid_decisions.csv'),hits,read('grid_cohort.csv')).items():same(p,rs)
 print('positions, nonempty, traces, named differences',len(slots),sum(bool(r['patch']) for r in slots),len(trace),sum(int(r['n']) for r in trace))
 print('SymPy stable arms before and after retry',sum(v['status']=='ok' for v in ext.values()),sum(v['status']=='ok' for v in {**ext,**retry}.values()))
 print('Grid arms',len(g),'OK')
if __name__=='__main__':
 os.chdir(here);run(here.parent if len(sys.argv)==1 else Path(sys.argv[1]).resolve())
