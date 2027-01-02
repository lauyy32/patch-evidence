"""Offline replay of Round 29 using the released records."""
import hashlib,subprocess,sys
from pathlib import Path
p=Path(__file__).resolve().parent
def fingerprints():
    return {f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in p.iterdir()
            if f.suffix in ('.gz','.csv')}
before=fingerprints()
for f in ('test_policy','evaluate','frontier','shift','external'):
    subprocess.run([sys.executable,'-B',str(p/(f+'.py'))],check=True)
assert before==fingerprints()
print(len(before),'numerical files unchanged (including inputs and verification receipts)')
