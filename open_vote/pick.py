"""Stop before calling providers that cannot affect the selected patch."""
import argparse,json,sys
from pathlib import Path
from refine import advanced
sys.path.append(str(Path(__file__).resolve().parents[1]/'selection'))
from edits import parse

def select(providers,history=None):
    """Ordered zero-argument callbacks producing a diff string, or None on failure.
    The schedule and per-source historical rates must be fixed before the first call.
    """
    if history is not None and any(not 0<=p<=1 for p in history):
        raise ValueError("Pass probabilities between 0 and 1")
    seen=[]
    def call(provider):
        text=provider()
        seen.append(text)
        if text is None or not text.strip() or len(text.encode('utf8'))>250000:
            return None
        return frozenset(parse(text)[0]['edit'])
    winner,n=advanced([lambda f=f:call(f) for f in providers],history)
    return dict(position=winner,calls=n,skipped=len(providers)-n,
                patch=seen[winner] if winner>=0 else None)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('files',nargs='+',type=Path)
    p.add_argument('--rates',nargs='+',type=float)
    args=p.parse_args()
    ans=select([lambda f=f:f.read_bytes().decode('utf8') for f in args.files],args.rates)
    ans.pop('patch')
    ans['selected']=str(args.files[ans['position']]) if ans['position']>=0 else None
    print(json.dumps(ans))
