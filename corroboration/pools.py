"""Use canonical identities, reorder both options and outcomes, preserve failures."""
import csv
from common import ROOT,read

def pools(dev=False):
    if not dev:
        with (ROOT/'prospect/identity.csv').open() as f:
            keep={r['task']:r['repo'] for r in csv.DictReader(f) if r['reason']=='keep'}
        y={t:z for t,r,z in read('prospect/outcomes.jsonl.gz')}
        func=dict(read('transfer/function.gz'))
    for g in sorted((ROOT/'prospect/inputs').glob('dev*.gz' if dev else 'external*.gz')):
        for _,r,t,z in read(g):
            if not dev and t not in keep:continue
            order=list(range(8,16))+list(range(8))
            p=[(int(i>=8),z[i][1],set(z[i][2]),z[i][5][1],
                z[i][5][2] if dev else y[t][i][5],0 if dev else func[t][j][1])
               for j,i in enumerate(order)]
            yield ('dev' if dev else '24'),(r if dev else keep[t]),t,p
    if dev:return
    y=dict(read('recheck/labels.gz'))
    for r,t,z in read('recheck/fresh.gz'):
        yield '25',r,t,[(x[0],x[1],set(x[2]),x[4],y[t][i][0],func[t][i][1]) for i,x in enumerate(z)]
    y=dict(read('transfer/extra_y.gz'))
    for r,t,z in read('transfer/extra.gz'):
        yield '26',r,t,[(x[0],x[1],set(x[2]),x[3],y[t][i],None) for i,x in enumerate(z)]
