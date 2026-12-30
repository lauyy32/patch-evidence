"""Select a candidate without executing a patch or accessing the target outcome.

Example: python selection/pick.py a.diff b.diff --peers other1.diff other2.diff
Pass the target attempts in run order. Provide one available diff per other
configuration. Keep targets and peers on the same issue and base revision.
"""
import argparse
from pathlib import Path
import json
import random
from edits import parse, comparison

def load(paths):
    valid,skipped=[],[]
    for path in paths:
        b=Path(path).read_bytes()
        if not b.strip() or len(b)>250000:
            skipped.append(str(path))
            continue
        valid.append((str(path),parse(b.decode('utf8'))))
    return valid,skipped

def pick(paths,peers=(),mode='consensus',seed=1901):
    data,skip=load(paths)
    bank,other=load(peers)
    if not data or (not bank and mode!='mix'):
        raise ValueError('Need a valid target and, outside mix mode, a nonempty peer bank')
    if bank and mode=='mix':
        raise ValueError('In mix mode pass all competing patches as targets, without --peers')
    rows=[]
    for i,(_, (x,shape)) in enumerate(data):
        group=[z[0] for j,(_,z) in enumerate(data) if i!=j]
        external=[z[0] for _,z in bank]
        feats={'shape_'+k:v for k,v in shape.items()}
        feats.update(comparison(x,group,'in_'))
        feats.update(comparison(x,external,'out_'))
        rows.append(dict(task='input',system='target',run=i,**{k:round(v,7) for k,v in feats.items()}))
    if mode=='panel' and len(data)>1:
        from learn import train, read, labels, columns
        a=read('dev')
        scores=train(a,labels(a,'dev'),rows,columns(a,'panel')).tolist()
    elif mode=='mix':
        from edits import jaccard
        scores=[sum(round(jaccard(x[0]['edit'],y[0]['edit']),7) for j,(_,y) in enumerate(data) if i!=j)/max(1,len(data)-1)
                for i,(_,x) in enumerate(data)]
    elif mode=='panel':
        scores=[.5]
    else:
        scores=[r['sim_out_edit'] for r in rows]
    key=lambda i:(round(scores[i],9),rows[i]['sim_in_edit'] if mode!='mix' else 0)
    top=max(key(i) for i in range(len(rows)))
    ties=[i for i in range(len(rows)) if key(i)==top]
    win=random.Random(seed).choice(ties) if mode=='mix' else ties[0]
    order=sorted(range(len(rows)),key=key,reverse=True)
    order.remove(win)
    return dict(selected=data[win][0],mode=mode,eligible_peers=len(bank),
                skipped=skip+other,tied=[data[i][0] for i in ties],
                ranking=[dict(file=data[i][0],score=round(scores[i],9),production_terms=rows[i]['shape_size'],
                              missing_majority_terms=rows[i]['miss_out_edit'] if bank else None)
                         for i in [win]+order])

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('targets',nargs='+')
    ap.add_argument('--peers',nargs='*',default=[])
    ap.add_argument('--mode',choices=['consensus','mix','panel'],default='consensus')
    ap.add_argument('--seed',type=int,default=1901,help='reproducible uniform tie-breaking in mix mode')
    args=ap.parse_args()
    print(json.dumps(pick(args.targets,args.peers,args.mode,args.seed),indent=2,ensure_ascii=False))
