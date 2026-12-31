"""Test provenance sensitivity only. Docker probes never import this module."""
import ast,json,re,sys,textwrap,tarfile,csv,gzip
from collections import defaultdict
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'prospect'))
from ingest import jobs,sha
from broker import RESULT
from timing import signature

def touched(hunk):
    """A set of names, or None for shared/ambiguous effects."""
    if '@@' not in hunk:return None
    header,*lines=hunk.splitlines()
    added=[s[1:] for s in lines if s.startswith('+')]
    edited=[s[1:] for s in lines if s.startswith(('+','-')) and s[1:].strip() and not s[1:].strip().startswith('#')]
    if not edited:return set()
    if any(re.search(r'\b(?:fixture|setUp\w*|tearDown\w*|setup_\w*|teardown_\w*|pytestmark|pytest_plugins|pytest_configure)\b',s) for s in edited):return None
    if not any(s.startswith('-') and s[1:].strip() for s in lines):
        try:
            body=ast.parse(textwrap.dedent('\n'.join(added))).body
            if body and all(isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)) and n.name.startswith('test') for n in body):
                return {n.name for n in body}
        except (SyntaxError,ValueError):pass
    names=set()
    current=None
    for i,line in enumerate([' '+header.split('@@')[-1].strip()]+lines):
        if not line:continue
        tag,s=line[0],line[1:]
        m=re.match(r'\s*(?:async\s+)?def\s+(\w+)',s)
        if m:current=m[1]
        elif re.match(r'\s*class\s+',s):current=None
        if tag not in '+-' or not s.strip() or s.lstrip().startswith('#'):continue
        if not current or not current.startswith('test'):return None
        if not s[0].isspace() and not m:return None
        if s.lstrip().startswith('@'):return None
        names.add(current)
    return names

def retain(j):
    tests=j['instance'].get('PASS_TO_PASS') or []
    if isinstance(tests,str):
        try:tests=json.loads(tests)
        except ValueError:tests=[]
    patch=j['instance'].get('test_patch') or ''
    blocked=set()
    changed=defaultdict(set)
    for part in re.split(r'(?m)^diff --git ',patch):
        paths=set(re.findall(r'^(?:--- a/|\+\+\+ b/)([^\t\n]+)',part,re.M))
        if any(x.endswith('conftest.py') for x in paths):return []
        hunks=re.split(r'(?m)(?=^@@ -)',part)[1:]
        for path in paths:
            if not hunks:blocked.add(path)
            for hunk in hunks:
                names=touched(hunk)
                if names is None:blocked.add(path)
                else:changed[path].update(names)
    return [sha(t)[:20] for t in tests if isinstance(t,str) and '::' in t and
            t.split('::')[0] not in blocked and t.split('::')[-1].split('[')[0] not in changed[t.split('::')[0]]]

def scan(pair):
    path,keys=pair
    output={}
    with tarfile.open(path,'r|gz') as z:
        for m in z:
            k=sha(m.name[:-5])
            if k not in keys:continue
            raw=z.extractfile(m).read()
            head=raw.split(b',\n  "prompt_token_ids":',1)[0]
            j=json.loads(head+b'}' if len(head)<len(raw) else head)
            output[k]=sorted(set(retain(j))&set(keys[k][1]))
    return output

def main(dir):
    keys=json.loads((dir/'views25.json').read_bytes())
    ids={}
    cache=dir/'func26.json'
    if not cache.exists():
        with ProcessPoolExecutor(4) as pool:
            for part in pool.map(scan,[(path,keys) for path,*_ in jobs(dir)]):
                ids.update(part)
                print(len(ids),flush=True)
        assert ids.keys()==keys.keys()
        cache.write_text(json.dumps(ids))
    ids=json.loads(cache.read_bytes())
    sig={k:[len(x),0] for k,x in ids.items()}
    for tag in ['combo2','iter2']:
        with tarfile.open(dir/tag/'rewards.tar.gz','r|gz') as z:
            for m in z:
                if not m.name.endswith('_rewards.json'):continue
                k=sha(m.name[:-len('_rewards.json')])
                if not ids.get(k):continue
                seen={}
                for status,test in RESULT.findall(json.load(z.extractfile(m)).get('output') or ''):
                    h=sha(test.strip())[:20]
                    seen[h]=min(seen.get(h,1),int(status=='PASSED'))
                sig[k][1]=-1 if any(seen.get(h)==0 for h in ids[k]) else int(all(seen.get(h)==1 for h in ids[k]))
    sys.path.insert(0,str(D.parent/'recheck'))
    from prepare import cohort,save
    tasks,prior=cohort(dir)
    rows=[[t,[sig[x[0]] for x in items]] for _,t,items in tasks]
    for path in sorted((D.parent/'prospect/inputs').glob('external*.gz')):
        for sp,r,t,z in map(json.loads,gzip.open(path)):
            rows.append([t,[sig[x[0]] for x in z[8:]+z[:8]]])
    save(D/'function.gz',rows)

if __name__=='__main__':main(Path(sys.argv[1]))
