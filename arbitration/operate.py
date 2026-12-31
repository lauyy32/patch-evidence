"""Apply CSPA to a pre-generated prefix and a lazy source provider. No provider is bundled."""
import argparse
from pathlib import Path
import json
from run import *
from archive import info
from certificate import elect
from cspa import serve

def export(path):
    items=load(path/'spring.gz')
    ev={k:material(t,SPRING) for k,t in items.items()}
    h,m,policies=train(items,load(path/'spring_y.gz'),SPRING,ev,False)
    value=dict(sources=SHARED,history=h.tolist(),models=[u.tolist() for u in m],
               policy=[x.tolist() for x in policies['cspa']])
    (ROOT/'model.json').write_text(json.dumps(value,indent=1)+'\n',encoding='utf8')

def decide_next(prefix,source,generate,remaining=1):
    """prefix contains four (diff_text, tool_log_json_text) pairs.
    generate(name) returns (diff_text, tool_log_json_text). Missing logs use '{}'.
    Remaining budget and returned incremental charge are in calls.
    """
    model=json.loads((ROOT/'model.json').read_bytes())
    ids={}
    def buy(index):
        diff,log=generate(model['sources'][index])
        return info(diff,log,ids),1
    a,k,cost=serve([info(d,l,ids) for d,l in prefix],model['sources'].index(source),
        np.array(model['history']),[np.array(u) for u in model['models']],
        [np.array(u) for u in model['policy']],buy,remaining)
    return dict(request=model['sources'][a] if a>=0 else None,position=k,additional_calls=cost)

def certified(targets,providers):
    """Fixed candidates, lazy external voters (zero argument functions returning diff text).
    Invalid voters consume one call. Position is zero based. No candidates gives -1.
    """
    ids={}
    def terms(text):
        z=info(text,'{}',ids)
        return set(z[2]) if z[0] else None
    old=[(i,terms(d)) for i,d in enumerate(targets)]
    valid=[(i,s) for i,s in old if s is not None]
    if not valid:return dict(position=-1,additional_calls=0)
    j,count=elect([s for i,s in valid],[lambda f=f:terms(f()) for f in providers])
    return dict(position=valid[j][0],additional_calls=count)

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--export',type=Path)
    ap.add_argument('targets',type=Path,nargs='*')
    ap.add_argument('--voters',type=Path,nargs='*',default=[])
    args=ap.parse_args()
    if args.export:export(args.export)
    else:
        result=certified([t.read_text(encoding='utf8') for t in args.targets],
                         [lambda t=t:t.read_text(encoding='utf8') for t in args.voters])
        print(json.dumps(result))
