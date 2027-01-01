"""Offline triage inputs from published fix submissions only. Do not execute submissions.
Usage: archive.py inputs CACHE or archive.py verdicts CACHE, with rankings locked first.
"""
import concurrent.futures, csv, gzip, hashlib, http.client, io, json, re, sys, threading, time
from collections import defaultdict
from pathlib import Path
from urllib.parse import quote
from urllib.request import urlopen
D = Path(__file__).resolve().parent
REV='da700fd1b2eb1a20b5bcee708bbd402931a08d58'
NAME='wx0602/FSE_DSPG'
SOURCES = {
    'base': ('RQ1','baseline','cve_description_validation_matrix','75a5acea0f9e1df7cf4f83ad1912af481c75e04e'),
    'vpp': ('RQ2','with_vpp','with_vuln_chain_validation_matrix','4acc1c2658b758ba9c587a58eacacecaabe3c5b6'),
    'boot': ('RQ3','bootstrapped_repair','with_selfgen_upstream_patch_matrix','8062ad83522962aea1b46e4924072afdc099a310'),
    'joint': ('RQ4','combined_strategy','with_selfgen_upstream_patch_and_vuln_chain_matrix','fcde52df71932301452445416e2092ec7169d3e0')}
TOOLS='agentless appatch openhands patchagent premm reinfix repairagent san2patch sweagent'.split()
OLD=set('exiv2 hdf5 hermes htslib icu jas jq llvm mruby pcap php py qjs tif v8 vim wabt wireshark xml'.split())
def digest(s):
    return hashlib.sha256(s.encode()).hexdigest()[:16]
def project(t):
    p=re.sub(r'-(master|main|v?\d+\.\d+(\.\d+)*)$','',t.split('_',1)[1].lower())
    return 'serritor' if p=='vsqdeveloper-serritor' else p

def manifest(q,cache):
    rq,kind,matrix,treeid=SOURCES[q]
    fp=cache/(q+'_index.json')
    if not fp.exists():
        raw=json.load(urlopen(f'https://api.github.com/repos/{NAME}/git/trees/{treeid}?recursive=1',timeout=25))
        assert not raw['truncated'] and raw['sha']==treeid
        index={i['path']:i['sha'] for i in raw['tree'] if i['type']=='blob' and
               ((i['path'].startswith(kind+'/') and i['path'].endswith('.patch')) or i['path']==f'result_analysis/{matrix}.csv')}
        fp.write_text(json.dumps(index,sort_keys=True))
    return json.loads(fp.read_text())

local=threading.local()
def rawfile(rq,path,oid):
    for retry in range(6):
        try:
            if not getattr(local,'conn',None):
                local.conn=http.client.HTTPSConnection('raw.githubusercontent.com',timeout=25)
            local.conn.request('GET',f'/{NAME}/{REV}/result/{rq}/'+quote(path))
            response=local.conn.getresponse()
            data=response.read()
            if response.status!=200:
                raise IOError(response.status)
            if hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()!=oid:
                raise ValueError('Git object differs')
            return data.decode('utf-8-sig',errors='replace')
        except (IOError,http.client.HTTPException):
            if getattr(local,'conn',None):local.conn.close()
            local.conn=None
            if retry==5:raise
            time.sleep(2**retry)

def atoms(text,t):
    # Same direction and 1/2-grams as PVBench, with within-file and exact-line context.
    out=set()
    name=''
    for line in text.splitlines():
        if line.startswith('+++ '):
            name=line[4:].split('\t')[0].removeprefix('b/')
            continue
        if line[:1] not in ('+','-') or line.startswith(('+++','---')):continue
        w=re.findall(r'[\w.]+|==|!=|>=|<=|<|>',line[1:])[:100]
        if not w: continue
        out.add((line[0],name,tuple(w)))
        for n in (1,2):
            out.update((line[0],tuple(w[i:i+n])) for i in range(len(w)-n+1))
    return sorted(digest(t+str(w)) for w in out)

def listing(cache):
    for q,(rq,kind,matrix,_) in SOURCES.items():
        ix=manifest(q,cache)
        assert f'result_analysis/{matrix}.csv' in ix
        for path,oid in sorted(ix.items()):
            if not path.endswith('.patch'):continue
            k,agent,record=path.split('/')
            assert k==kind
            t=record[:-6]
            p=project(t)
            if p in OLD or agent not in TOOLS:continue
            key=digest(rq+'/'+path)
            yield q,digest(p),digest(t),key,agent,rq,path,oid

def inputs(cache):
    jobs=list(listing(cache))
    memo=cache/'ids.jsonl'
    seen=dict(map(json.loads,memo.read_text().splitlines())) if memo.exists() else {}
    def extract(row):
        q,p,t,key,ag,rq,path,oid=row
        return key,atoms(rawfile(rq,path,oid),t)
    print('accepted index',len(jobs),len(seen),flush=True)
    with concurrent.futures.ThreadPoolExecutor(8) as pool,memo.open('a') as f:
        tasks=[pool.submit(extract,row) for row in jobs if row[3] not in seen]
        for i,future in enumerate(concurrent.futures.as_completed(tasks)):
            key,ids=future.result()
            print(json.dumps([key,ids]),file=f,flush=True)
            seen[key]=ids
            if i%200==0:print('indexed',len(seen),flush=True)
    assert len(seen)==len(jobs)
    out=[]
    ids=defaultdict(dict)
    for q,p,t,key,ag,rq,path,oid in jobs:
        atom=[ids[t].setdefault(w,len(ids[t])) for w in seen[key]]
        out.append([q,p,t,key,ag,atom])
    for q in SOURCES:
        g=[row for row in out if row[0]==q]
        print(q,len(g),sum(bool(x[-1]) for x in g),len({r[1] for r in g}),len({r[2] for r in g}))
    (D/'incidence.gz').write_bytes(gzip.compress(json.dumps(out,separators=(',',':')).encode(),mtime=0))

def verdicts(cache):
    from rank import check
    check()
    labels={}
    for q,(rq,kind,matrix,_) in SOURCES.items():
        path=f'result_analysis/{matrix}.csv'
        reader=csv.DictReader(io.StringIO(rawfile(rq,path,manifest(q,cache)[path])))
        assert reader.fieldnames==['target_id']+TOOLS
        for row in reader:
            for tool in TOOLS:
                s=row[tool].strip().lower()
                assert s in ('success','repair_failed','compile_error','empty'),s
                key=digest(f"{rq}/{kind}/{tool}/{row['target_id']}.patch")
                assert key not in labels
                labels[key]=dict(success='pass',repair_failed='fail',compile_error='build',empty='unknown')[s]
    rows=list(listing(cache))
    unmatched=sum(x[3] not in labels for x in rows)
    print('nonjoins',unmatched)
    if unmatched: raise RuntimeError('unmatched archive keys')
    with (D/'labels.csv').open('w',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['id','verdict'])
        w.writerows(sorted((key,labels[key]) for _,_,_,key,*_ in rows))

if __name__=='__main__':
    _,phase,folder=sys.argv
    cache=Path(folder)
    cache.mkdir(parents=True,exist_ok=True)
    {'inputs':inputs,'verdicts':verdicts}[phase](cache)
