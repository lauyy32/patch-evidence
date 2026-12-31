"""Rebuild the exact pre-grade feature streams and recompute frozen predictions."""
import gzip,hashlib,json,sys,shutil,tempfile
from pathlib import Path
from stats24 import HERE

def pack(folder):
    d=HERE/'inputs'
    d.mkdir(exist_ok=True)
    for tag in ('dev','external'):
        # Preserve the raw stream order, with no public text or model completions.
        rows=list(gzip.open(folder/(tag+'_inputs.gz'),'rb'))
        for i in range(0,len(rows),160):
            with (d/f'{tag}_{i:04d}.gz').open('wb') as raw,gzip.GzipFile(filename='',mode='wb',fileobj=raw,mtime=0) as f:
                f.writelines(rows[i:i+160])


def verify():
    import stats24,policy
    from grade24 import LOCK
    with tempfile.TemporaryDirectory() as d:
        folder=Path(d)
        for tag in ('dev','external'):
            with (folder/(tag+'_inputs.gz')).open('wb') as f:
                for file in sorted((HERE/'inputs').glob(tag+'_*.gz')):
                    with file.open('rb') as src:shutil.copyfileobj(src,f)
        stats24.HERE=folder
        policy.main(folder,'predict')
        stats24.HERE=HERE
        actual=hashlib.sha256((folder/'predictions.csv').read_bytes()).hexdigest()
        print(actual)
        assert actual==LOCK


if __name__=='__main__':
    if len(sys.argv)>1:pack(Path(sys.argv[1]))
    else:verify()
