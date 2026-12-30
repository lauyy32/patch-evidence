"""Read local SWE-rebench trajectory shards, emit numeric features and a row manifest."""
from pathlib import Path
from collections import Counter, defaultdict
import csv, gzip, hashlib, json, re, sys
from edits import parse, comparison
from concurrent.futures import ProcessPoolExecutor

ROOT = Path(__file__).resolve().parent
SIZES = {'dev':37, 'test':9}
COLUMNS = ['trajectory_id','instance_id','repo','programming_language','agent_config_id','run_index','model_patch']
META = ['id','task','repo','language','system','run','patch','bank']
def sha(b):
    return hashlib.sha256(b).hexdigest()

def sources(raw,split):
    n = SIZES[split]
    return [Path(raw)/f'train-{i:05d}-of-{n:05d}.parquet' for i in range(n)]

def exclusions():
    w=ROOT.parent/'witness'
    return set((w/'prior.txt').read_text().splitlines()) | {
        r['repo'].lower() for r in json.loads((w/'cohort.json').read_bytes()).values()}

def events(text):
    # Never deserialize the evaluation object within trajectory. Only parse the events array.
    m = re.search(r'(?<!\\)"events"\s*:\s*(?=\[)',text or '')
    if not m:
        return []
    raw,_ = json.JSONDecoder().raw_decode(text,m.end())
    return [e for e in raw if e.get('type') in ('tool_result','tool_call','file_change')]

def read_shard(job):
    import pyarrow.parquet as pq
    split,f,mode = job
    blocked = exclusions() if split=='test' else set()
    if mode=='logs':
        from checks import summarize
    columns = COLUMNS + (['trajectory'] if mode=='logs' else [])
    data,flow = [],Counter()
    for batch in pq.ParquetFile(f).iter_batches(columns=columns,batch_size=12):
        for row in batch.to_pylist():
            flow['raw']+=1
            if row['repo'].lower() in blocked:
                flow['old']+=1
                continue
            patch = row['model_patch'] or ''
            if not patch.strip():
                flow['blank']+=1
                continue
            b=patch.encode()
            if len(b)>250000:
                flow['large']+=1
                continue
            uid = row['trajectory_id']
            if mode=='logs':
                ev=events(row['trajectory'])
                if not ev:
                    flow['no_tool_events']+=1
                data.append((uid,summarize(ev,parse(patch)[0]['files'])))
            else:
                data.append((row['instance_id'],row['repo'],row['programming_language'],
                             row['agent_config_id'],row['run_index'],uid,sha(b),patch))
    return data,flow

def one_task(rows):
    rows.sort()
    assert len({row[:3] for row in rows})==1
    groups = defaultdict(list)
    items = {}
    for k,r,l,s,i,t,h,d in rows:
        groups[s].append((i,t,h))
        if h not in items:
            items[h] = parse(d)
    out = []
    for s,group in groups.items():
        if len({h for _,_,h in group}) < 2:
            continue
        # Extra information arm: first valid submission from each OTHER configuration.
        bank = [items[g[0][2]][0] for name,g in groups.items() if name!=s]
        assert len({i for i,_,_ in group})==len(group)
        for i,t,h in group:
            meta = (t,k,r,l,s,i,h,len(bank))
            x,shape = items[h]
            local = [items[a][0] for _,q,a in group if q!=t]
            feats = {'shape_'+key:v for key,v in shape.items()}
            feats.update(comparison(x,local,'in_'))
            feats.update(comparison(x,bank,'out_'))
            out.append((meta,feats))
    return out

def dump(path,data):
    path.write_bytes((json.dumps(data,ensure_ascii=False,sort_keys=True,indent=1)+'\n').encode())

def compress(path,rows):
    import io
    buf=io.StringIO()
    csv.writer(buf,lineterminator='\n').writerows(rows)
    path.write_bytes(gzip.compress(buf.getvalue().encode(),compresslevel=6,mtime=0))

def main(raw,split,mode,out):
    out = Path(out)
    out.mkdir(exist_ok=True,parents=True)
    files = sources(raw,split)
    rows,flow = [],Counter()
    with ProcessPoolExecutor(max_workers=4) as workers:
        for records,counts in workers.map(read_shard,[(split,f,mode) for f in files]):
            rows.extend(records)
            flow.update(counts)
        if mode=='logs':
            assert len(rows)==len(dict(rows))
            dump(out/(split+'_logs.json'),dict(rows))
            dump(out/(split+'_logflow.json'),dict(flow))
            print(split,mode,flow,flush=True)
            return
        by_task=defaultdict(list)
        for row in rows:
            by_task[row[0]].append(row)
        print(split,mode,len(rows),len(by_task),flow,flush=True)
        result = [item for task in workers.map(one_task,[by_task[k] for k in sorted(by_task)]) for item in task]
    flow['uncompetitive']=len(rows)-len(result)
    flow['positions']=len(result)
    flow['pools']=len({(m[1],m[4]) for m,_ in result})
    flow['tasks']=len({m[1] for m,_ in result})
    flow['repos']=len({m[2] for m,_ in result})
    assert len({m[0] for m,_ in result})==len(result)
    keys=sorted(result[0][1])
    compress(out/(split+'_edits.csv.gz'),[META+keys]+[list(m)+[round(f[k],7) for k in keys] for m,f in result])
    dump(out/(split+'_flow.json'),dict(flow))
    dump(out/(split+'_sources.json'),{f.name:sha(f.read_bytes()) for f in files})
    print(split,flow,flush=True)

def join(split,tmp):
    with gzip.open(tmp/(split+'_edits.csv.gz'),'rt',encoding='utf8') as f:
        table=list(csv.reader(f))
    logs=json.loads((tmp/(split+'_logs.json')).read_bytes())
    keys=sorted(next(iter(logs.values())))
    table[0].extend('log_'+k for k in keys)
    for row in table[1:]:
        obj=logs[row[0]]
        assert sorted(obj)==keys
        row.extend(round(obj[k],7) for k in keys)
    compress(ROOT/(split+'.csv.gz'),table)
    for suffix in ['flow','sources','logflow']:
        name=split+'_'+suffix+'.json'
        (ROOT/name).write_bytes((tmp/name).read_bytes())

if __name__=='__main__':
    raw,split,mode,tmp=sys.argv[1:]
    if mode=='join':
        join(split,Path(tmp))
    else:
        assert mode in ('edits','logs')
        main(raw,split,mode,tmp)
