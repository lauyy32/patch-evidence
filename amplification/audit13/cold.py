from pathlib import Path
import sys,shutil
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from lib import *
import build,run,selectbank,evidence,predict,lock,concurrent.futures as cf
lock.check('protocol.lock');lock.check('prediction.lock')
C=HERE/'cold';CA=C/'archive';CW=C/'data';CO=C/'results'
for p in CA,CW,CO:p.mkdir(parents=True,exist_ok=True)
for mod in build,run,selectbank,evidence,predict:
 mod.A=CA;mod.W=CW;mod.O=CO
if __name__=='__main__':
 assert not any(CA.iterdir()),'cold destination must be empty'
 shutil.copy2(W/'exclude.txt',CW/'exclude.txt')
 build.index()
 for f in ['index.json','batches.json','vault.json']:assert (W/f).read_bytes()==(CW/f).read_bytes()
 def work(i):
  if i<0:return run.run(-1,'dev')
  build.work(i);run.run(i,'control')
 with cf.ThreadPoolExecutor(3) as pool:list(pool.map(work,[8,2,1,3,0,9,7,5,6,4,-1]))
 selectbank.main();evidence.develop()
 # Preserve original input panel for the candidate retest; report any differences in the newly derived list separately.
 shutil.copyfile(CW/'bank.json',CW/'rebuilt-bank.json')
 print('same_bank',read(CW/'bank.json')==read(W/'bank.json'),flush=True)
 shutil.copyfile(W/'bank.json',CW/'bank.json')
 with cf.ThreadPoolExecutor(3) as pool:list(pool.map(lambda i:run.run(i,'blind'),[8,2,1,3,0,7,6,5,4,9]))
 print('full cold repeat complete',flush=True)
