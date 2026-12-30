"""Offer a deterministic, independently ordered DeepSeek V4 Flash panel to one-shot code-only judges."""
from pathlib import Path as P
import json,re,hashlib
read=lambda p:json.loads(P(p).read_bytes())
pools=read('pools.json')
reps=[]
P('panels').mkdir(exist_ok=True)
for k,v in sorted(read('cohort.json').items()):
    if v['split']!='test':continue
    g=pools[k]['target'].get('deepseek-v4-flash')
    if not g:continue
    pos=sorted(range(len(g)),key=lambda j:hashlib.sha256(('direct-19'+g[j]['t']).encode()).hexdigest())
    ix=len(reps)
    prompt=P('issues',k).read_text(encoding='utf8')
    text=prompt[:1300]+('\n...\n'+prompt[-500:] if len(prompt)>1300 else '')
    for n,j in enumerate(pos):
        raw=P('diffs',g[j]['h']).read_text(encoding='utf8')
        lines=[]
        for block in re.split('(?m)^diff --git ',raw):
            if not block or 'test' in block.splitlines()[0].lower():continue
            lines+= [l for l in block.splitlines() if l.startswith(('+++','+','-','@@'))]
        text+='\nCandidate '+str(n)+'\n'+'\n'.join(lines)[:1850]+'\n'
    P('panels',str(ix)+'.txt').write_bytes(text.encode())
    reps.append((k,pos,hashlib.sha256(text.encode()).hexdigest()))
P('panels.json').write_text(json.dumps(reps))
print(len(reps))
