from lib import *
import datetime
def check(name):
 for k,h in read(R/name).items():
  assert sha((R/k).read_bytes())==h,k
def freeze(stage):
 files=([*R.glob('*.py'),R/'Amp.java',R/'Build.java',R/'PLAN.md',R/'evo.jar',*W.glob('*.*'),*A.glob('bin*.tar.gz'),*A.glob('control*.gz'),A/'dev-1.gz'] if stage=='protocol' else [R/'protocol.lock',*A.glob('blind*.gz'),O/'predictions.csv',O/'orders.json',O/'random.csv'])
 if stage!='protocol':check('protocol.lock')
 lock=R/(stage+'.lock');assert not lock.exists()
 save(lock,{p.relative_to(R).as_posix():sha(p.read_bytes()) for p in files})
 print(stage,datetime.datetime.now(datetime.timezone.utc),len(files),sha(lock.read_bytes()))
if __name__=='__main__':
 assert sys.argv[1] in ('protocol','prediction')
 freeze(sys.argv[1])
