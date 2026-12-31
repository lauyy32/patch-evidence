"""Callable API and local diff demo. No network, model or shell invocation."""
import argparse
from pathlib import Path
import sys
from pick import pick
from power import select

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'selection'))
from edits import parse


def terms(text):
    if not text or not text.strip() or len(text.encode('utf8'))>250000:
        return None
    return parse(text)[0]['edit']


def choose(targets,providers,rule='omit'):
    """targets are diff strings. Each provider returns a diff or None."""
    valid = [(i,x) for i,d in enumerate(targets) if (x:=terms(d)) is not None]
    if not valid:
        return -1,0
    pool = [x for _,x in valid]
    calls = [lambda p=p:terms(p()) for p in providers]
    if rule=='omit':
        i,k = select(pool,calls)
    else:
        mode,b = {'ht':('micro',.3),'tv':('pair',.3),'j':('pair',1),'cover':('micro',0)}[rule]
        i,k = pick(pool,calls,mode,b)
    return valid[i][0],k


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('targets',type=Path,nargs='+')
    p.add_argument('--peers',type=Path,nargs='*',default=[])
    p.add_argument('--rule',choices=['omit','ht','tv','j','cover'],default='omit')
    args = p.parse_args()
    pos,n = choose([f.read_text(encoding='utf8') for f in args.targets],
                   [lambda f=f:f.read_text(encoding='utf8') for f in args.peers],args.rule)
    print('Selected',args.targets[pos] if pos>=0 else None,'references used',n,'of',len(args.peers))
