"""Replay published R27 outputs from a clean checkout, with no new external executions."""
import hashlib, subprocess, sys, tempfile
from pathlib import Path
D=Path(__file__).resolve().parent

def signatures():
    return {p.relative_to(D):hashlib.sha256(p.read_bytes()).hexdigest() for p in D.rglob('*')
            if p.suffix in ('.csv','.json','.gz','.xz','.sha256')}

def main():
    initial=signatures()
    def run(path,*args):
        print('Checking',path,flush=True)
        subprocess.run([sys.executable,'-B',str(D/path),*args],cwd=D.parent,check=True)
    for path in ['certificate/test_certificate','certificate/replay','ordinary','pilots',
                 'provenance/check_scope','provenance/evaluate_provenance','behavior/replay',
                 'behavior/contrast','behavior/intervention','behavior/expanded','sparse',
                 'witnesses','matched','demand','cutoff']:
        run(path+'.py')
    for method in ('grade','audit','explore','decompose'):
        run('safety/'+method+'.py','--check')
    with tempfile.TemporaryDirectory() as td:
        for method in ('archive','family','grade_family'):run(method+'.py',td)
    final=signatures()
    changes=[str(p) for p in set(initial)|set(final) if initial.get(p)!=final.get(p)]
    if changes:raise RuntimeError('Changed files (check Python/NumPy/line endings): '+str(changes))
    print('All replay checks passed.',len(final),'data file hashes unchanged.')

if __name__=='__main__':main()
