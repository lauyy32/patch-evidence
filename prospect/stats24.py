"""Paired, issue-weighted means with project resampling."""
from collections import defaultdict
import numpy as np
import csv
from pathlib import Path
HERE=Path(__file__).resolve().parent


def write(name,rows):
    with (HERE/name).open('w',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


def stats(groups):
    keys,idx=np.unique(groups,return_inverse=True)
    n=len(keys)
    assert n>=2
    size=np.bincount(idx)
    counts=np.random.default_rng(2401).multinomial(n,[1/n]*n,size=10000).astype(float)
    denom=counts@size
    def run(a,b):
        a,b=np.asarray(a),np.asarray(b)
        delta=np.bincount(idx,weights=a-b).round(10)
        lo,hi=np.percentile(counts@delta/denom,[2.5,97.5])
        loo=min((delta.sum()-delta)/(len(groups)-size))
        vals=[a.mean(),b.mean(),(a-b).mean(),lo,hi,loo,np.mean(delta/size)]
        return dict(n=len(groups),repos=n,**dict(zip(('value','base','delta','lo','hi','loo','equal_repo'),
                np.round(vals,6))),positive=sum(delta>0),negative=sum(delta<0))
    return run
