"""No label, test patch, trajectory, or gold code column in this process."""
from base import *
TOKEN=re.compile(r'[A-Za-z_][\w!?]*|\d+|=>|->|==|!=|[{}()\[\].,:]')
TEST=re.compile(r'(^|/)(tests?|specs?|__tests__|benchmarks?|docs?|examples?|fixtures?|testdata|testing)(/|$)|(?:tests?|spec)\.\w+$|^test_',re.I)
LANG=set('clj cljc cljs dart ex exs erl hrl fs fsx fsi hs lhs jl kt kts lua ml mli r scala swift'.split())
def patch(diff):
    files=set();added=set();deleted=set();atoms=set();lines=[]
    path='';active=False
    for line in diff.splitlines():
        if line.startswith('diff --git '):active=False;path=''
        elif not active and line.startswith(('--- a/','+++ b/')):path=line[6:].split('\t')[0]
        elif line.startswith('@@ '):
            active=bool(path and not TEST.search(path) and path.split('.')[-1].lower() in LANG)
        elif active and line.startswith(('+','-')):
            raw=line[1:].strip()
            if not raw or raw.startswith(('# ','//','-- ',';;','/*','* ','% ')):continue
            parts=TOKEN.findall(raw)[:150]
            if not parts:continue
            files.add(path)
            dst=added if line[0]=='+' else deleted
            dst.update(s for s in parts if len(s)>1)
            atoms.update((path,line[0],s) for s in parts)
            atoms.update((path,line[0],s,z) for s,z in zip(parts,parts[1:]))
            if line[0]=='+':lines.append(set(parts))
    return atoms,added,deleted,lines,files

def issue(text):
    # Assert separately on called names and adjacent arguments, and names in literal code spans.
    words={s for s in TOKEN.findall(text) if len(s)>2}
    named=set()
    for fragment in re.findall(r'(?<!\x60)\x60([^\x60\n]{1,130})\x60(?!\x60)',text):
        named.update(v for v in TOKEN.findall(fragment) if len(v)>2)
    pairs=set()
    for name,args in re.findall(r'(\b[A-Za-z_][\w!?]{2,})\s*\(([^()\n]{0,140})\)',text):
        named.add(name)
        pairs.update((name,v) for v in TOKEN.findall(args) if len(v)>1 and v!=name)
    named.update(re.findall(r'\b(?:[A-Za-z]\w*_[a-zA-Z]\w*|[A-Za-z]\w*[a-z][A-Z]\w*)\b',text))
    return words,named,pairs

def assertions(view,text):
    words,names,pairs=issue(text)
    def one(v):
        _,a,d,lines,files=v
        return [a&words,a&names,{p for p in pairs if p[0] in a and p[1] in a and any(p[0] in l and p[1] in l for l in lines)},
                (d-a)&names]
    evidence=list(map(one,view))
    def norm(k):return max(1,len(set().union(*(z[k] for z in evidence))))
    sizes=list(map(norm,range(4)))
    result=[]
    for v,z in zip(view,evidence):
        # The number of distinct supported assertions is bounded by the observed union.
        w,a,b,d=[len(s)/n for s,n in zip(z,sizes)]
        contract=(a+.5*b)/(1+.5*int(any(u[2] for u in evidence)))
        result.append([round(s,9) for s in (w,contract,w if not any(u[1] for u in evidence) else contract,d)])
    return result
def records(folder):
    import pyarrow.parquet as pq
    prior=old()
    header=['repo','instance_id','language','problem_statement','problem_statement_base']
    tasks={x['instance_id']:x for x in pq.read_table(folder/'hard.parquet',columns=header).to_pylist()
           if x['repo'].lower().split('/')[-1] not in prior}
    groups=defaultdict(list)
    cols=['instance_id','run_index','agent_config_id','company','model_patch','initial_statement_matches_release']
    for f in sorted((folder/'Longtail-SWE-trajectories').glob('*.parquet')):
        for x in pq.read_table(f,columns=cols).to_pylist():
            t=x['instance_id']
            if t not in tasks:continue
            m=x['agent_config_id'];i=x['run_index'];v=x['model_patch'] or ''
            valid=bool(v.strip()) and len(v.encode())<=250000
            groups[t,i].append([key(t+str(i)+m),m,x['company'],int(valid),int(bool(x[cols[-1]])),patch(v if valid else '')])
    result=[]
    for (t,i),rows in sorted(groups.items()):
        assert len(rows)==len(set(v[1] for v in rows))==11
        meta=tasks[t]
        ids={};rows.sort()
        def project(j):
            fields=assertions([v[-1] for v in rows],meta['problem_statement'+j] or '')
            return fields
        full=project('');brief=project('_base')
        zz=[[k,m,c,v,b,sorted(ids.setdefault(a,len(ids)) for a in sorted(x[0])),u,f]
            for (k,m,c,v,b,x),u,f in zip(rows,full,brief)]
        result.append([meta['repo'].lower(),t,meta['language'],i,zz])
    assert len(result)==3*len(tasks)
    print('Longtail',len(tasks),len({x['repo'] for x in tasks.values()}),len(groups),Counter(x['language'] for x in tasks.values()))
    compact('longtail.gz',result)
def predict():
    out=[]
    for repo,t,lang,run,rows in load('longtail.gz'):
        for mode in ['all','match']:
            z=[v for v in rows if v[3] and (mode=='all' or v[4])]
            a=scores([set(v[5]) for v in z])
            methods=['ao','ptv','ht','j','omit','sct','spectral']
            arms={m:[v[m] for v in a] for m in methods}
            for m in methods:
                for tag,col,index in [('words',6,0),('api',6,2),('brief',7,2)]:
                    arms[tag+'_'+m]=[v[m]+.25*row[col][index] for v,row in zip(a,z)]
            arms['api_only']=[v[6][2] for v in z]
            arms['word_only']=[v[6][0] for v in z]
            arms['first']=[0]*len(z)
            arms['largest']=[len(v[5]) for v in z]
            arms['shortest']=[-len(v[5]) for v in z]
            def choose(s):
                return z[max(range(len(z)),key=lambda j:round(s[j],12))][0] if z else '-'
            out.append(dict(repo=repo,task=t,lang=lang,run=run,mode=mode,n=len(z),
                        separates=int(len({v[6][1] for v in z})>1),**{m:choose(x) for m,x in arms.items()}))
    write('longtail_lock.csv.gz',out)
if __name__=='__main__':
    if len(sys.argv)>1:records(Path(sys.argv[1]))
    predict()
