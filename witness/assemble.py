"""Rows keyed by trajectory, preserving independent model pools. No access to outcomes."""
from sources import *
from collections import defaultdict,Counter
# Disjoint shadow systems for predicting scenario sensitivity. Five attempts per target.
SHADOW=['claude-opus-4-8-tools-2026','gemini-31-pro-preview-tools','glm-52','gpt-55-2026-04-23-xhigh-tools-2026',
        'qwen-36-27b','gemma-4-31B','deepseek-v32-tools-no-demo','laguna-m1-tools-no-demo']
SYSTEMS=['claude-sonnet-4-6-tools-2026','gpt-54-2026-03-05-medium-tools-2026','deepseek-v4-flash',
         'deepseek-v4-pro-tools-no-demo','gemini-3-5-flash-tools','glm-47-tools-no-demo','glm-51-tools-no-demo',
         'kimi-k26-tools-no-demo','mimo-v2.5-pro','minimax-m3-tools-2026','qwen-36-moe-35b','qwen35-397b-a17b-tools-no-demo']
def files():
    fs=sorted(P('raw').glob('*of-00037.parquet'))
    assert len(fs)==37
    return fs
def rows(cols):
    for f in files():
        for b in pq.ParquetFile(f).iter_batches(columns=cols,batch_size=32):
            yield from b.to_pylist()
def split():
    d=load('cohort.json')
    ids=set(k for k,v in d.items() if v['split'] in ('dev','test'))
    raw=defaultdict(list)
    P('diffs').mkdir(exist_ok=True)
    for t in rows('trajectory_id instance_id agent_config_id run_index model_patch'.split()):
        k=t['instance_id']
        if k not in ids or not t['agent_config_id'].startswith('swelike-py/'):continue
        s=t['agent_config_id'].split('/')[1];idx=t['run_index']
        if s not in SHADOW+SYSTEMS or (s in SHADOW and idx!=0):continue
        text=t['model_patch'] or ''
        uid=sha(text)
        ok=bool(text.strip()) and len(text.encode())<=250000
        if ok:P('diffs',uid).write_bytes(text.encode())
        raw[k].append(dict(t=t['trajectory_id'],s=s,i=idx,h=uid,valid=ok))
    assert set(raw)==ids
    pools={}
    for k in sorted(ids):
        groups=defaultdict(list)
        for a in sorted(raw[k],key=lambda a:(a['s'],a['i'],a['t'])):
            if a['valid']:groups[a['s']].append(a)
        target={s:groups[s] for s in SYSTEMS if len({a['h'] for a in groups[s]})>=2}
        used=set(a['h'] for g in target.values() for a in g)
        sh=[]
        for s in SHADOW:
            for a in groups[s]:
                if a['h'] not in used:sh.append(a);used.add(a['h'])
        pools[k]=dict(shadow=sh,target=target)
    dump('pools.json',pools)
    dump('rows.json',raw)
    dump('input_hashes.json',{p.name:sha(p.read_bytes()) for p in files()+[P('raw/2026_03-00000-of-00001.parquet')]+sorted(P('src').glob('*.tgz'))})
    for split in ['test','dev']:
        pp=[p for k,p in pools.items() if d[k]['split']==split]
        print(split,len(pp),sum(len(p['target']) for p in pp),sum(len(g) for p in pp for g in p['target'].values()),sum(len(p['shadow']) for p in pp))
if __name__=='__main__':split()
