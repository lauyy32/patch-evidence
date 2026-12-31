"""Offline replay in a temporary copy. Run from any cwd."""
import hashlib,os,shutil,subprocess,sys,tempfile
from pathlib import Path
D=Path(__file__).resolve().parent

def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    with tempfile.TemporaryDirectory() as temp:
        tmp=Path(temp)/'recheck'
        tmp.mkdir()
        for p in D.glob('*.py'):shutil.copyfile(p,tmp/p.name)
        for p in list(D.glob('*.gz'))+[D/'support.json',D/'lock.txt']:
            shutil.copyfile(p,tmp/p.name)
        for folder in ('prospect','asymmetric','witness','selection','arbitration'):
            (tmp.parent/folder).mkdir()
        for name in ['prospect/security.csv','prospect/identity.csv','prospect/ceilings.csv',
                     'prospect/stats24.py','prospect/outcomes.jsonl.gz','prospect/predictions.csv',
                     'asymmetric/power.py','asymmetric/pick.py']:
            shutil.copyfile(D.parent/name,tmp.parent/name)
        shutil.copytree(D.parent/'prospect/inputs',tmp.parent/'prospect/inputs')
        for key in ('cohort','pools','labels','features','obs','plans'):
            shutil.copyfile(D.parent/'witness'/(key+'.json'),tmp.parent/'witness'/(key+'.json'))
        for name in ('select25','evaluate','approval','triage','audit','external','explore','budget'):
            print(name,flush=True)
            subprocess.run([sys.executable,'-B',str(tmp/(name+'.py'))],check=True,
                   env=dict(os.environ,OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',PYTHONUTF8='1'))
        expected={p.name:digest(p) for p in D.glob('*.csv')}
        actual={p.name:digest(p) for p in tmp.glob('*.csv')}
        assert actual==expected,sorted(k for k in expected.keys()|actual.keys() if actual.get(k)!=expected.get(k))
        print(len(actual),'CSV files reproduced, byte for byte')
if __name__=='__main__':main()
