"""Project cohort selected from titles, before target patch or result access."""
from pathlib import Path as P
import sys, json, hashlib, re, time, urllib.request as u, concurrent.futures as cf, tarfile
sys.path[:0]=[p for p in ('D:/round17/deps','D:/round18/deps') if P(p).exists()]
import pyarrow.parquet as pq

# Lightweight Python, ordinary offline functional repairs. Dev is historical repo only.
TEST="""sqlglot fromager mempalace montepy canvasapi iceberg-python rapid-mlx
scim2-models reframe ytmusicapi marshmallow anyio param build exstruct sql-metadata
wtforms huggingface_hub fusesoc click sqlfluff isort schemathesis vera virtualizarr
hydrolib-core copier smolvm ramalama spack docsight mtplx qcodes pygraphistry
nicegui eodag toqito tespy pygeoapi meltano""".split()
DEV=['loguru','psd-tools','tox']
def sha(x):return hashlib.sha256(x if type(x)==bytes else x.encode()).hexdigest()
def dump(f,x):P(f).write_bytes((json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(',',':'))+'\n').encode())
def load(f):return json.loads(P(f).read_bytes())
def getcohort():
    prior=set(P('prior.txt').read_text().splitlines())
    tasks=pq.read_table('raw/2026_03-00000-of-00001.parquet',columns=['instance_id','repo','base_commit','problem_statement']).to_pylist()
    out={}
    for t in tasks:
        name=t['repo'].lower().split('/')[-1]
        old=t['repo'].lower() in prior
        split='dev' if old and name in DEV else 'excluded_old' if old else 'test' if name in TEST else 'outside'
        if re.search(r'(?i)\b(?:CVE-\d|vulnerabilit\w+|exploit|XSS|SSRF|remote code execution|path traversal|authentication bypass|injection attack)\b',t['problem_statement']):split='outside'
        k=t['instance_id']
        assert re.fullmatch(r'[\w.-]+',k) and re.fullmatch('[0-9a-f]{40}',t['base_commit']) and re.fullmatch(r'[\w.-]+/[\w.-]+',t['repo'])
        out[k]=dict(repo=t['repo'],base=t['base_commit'],split=split,issue=sha(t['problem_statement']))
        if split in ('dev','test'):
            P('issues').mkdir(exist_ok=True)
            P('issues',k).write_bytes(t['problem_statement'].encode())
    dump('cohort.json',out)
    return out
def download(item):
    k,t=item
    if t['split'] not in ('dev','test'):return
    path=P('src',k+'.tgz')
    if path.exists():return
    url='https://codeload.github.com/'+t['repo']+'/tar.gz/'+t['base']
    for j in range(3):
        try:
            with u.urlopen(url,timeout=60) as r:
                b=r.read(80*1024**2)
                if r.read(1):print(k,'too large',flush=True);return
            assert b.startswith(b'\x1f\x8b')
            path.write_bytes(b)
            print(k,len(b),flush=True);return
        except Exception as e:print(k,type(e).__name__,str(e)[:65],flush=True);time.sleep(1)
if __name__=='__main__':
    d=getcohort()
    for s in ['dev','test','excluded_old','outside']:
        print(s,sum(t['split']==s for t in d.values()),len(set(t['repo'] for t in d.values() if t['split']==s)))
    if 'fetch' in sys.argv:
        P('src').mkdir(exist_ok=True)
        with cf.ThreadPoolExecutor(7) as p:list(p.map(download,d.items()))
