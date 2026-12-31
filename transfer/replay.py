"""Recompute decisions and tables in a fresh folder, including both locked rankings."""
import tempfile,sys,os,shutil,subprocess,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
    with tempfile.TemporaryDirectory() as name:
        tmp=Path(name)
        for label in ('transfer','recheck','prospect','witness','selection','asymmetric'):
            shutil.copytree(ROOT/label,tmp/label,ignore=shutil.ignore_patterns('__pycache__','.git'))
        folder=tmp/'transfer'
        for p in folder.glob('*.csv'):
            if p.name not in ('post.csv','extra_lock.csv'):p.unlink()
        for key in ('rank26','security','accuracy','extension','pool','joint','behavior','runtime26','test_controller'):
            print(key,flush=True)
            subprocess.run([sys.executable,'-B',str(folder/(key+'.py'))],check=True,cwd=tmp,
                env=dict(os.environ,OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',PYTHONUTF8='1'))
        def hashes(d):return {p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in d.glob('*.csv')}
        a,b=hashes(ROOT/'transfer'),hashes(folder)
        assert a==b,[k for k in a.keys()|b.keys() if a.get(k)!=b.get(k)]
        print('verified',len(a),'tables including two inputs')
if __name__=='__main__':main()
