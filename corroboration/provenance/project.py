"""Project retained archival tests to the original R26 candidate order."""
from pathlib import Path
import sys,gzip,json,csv,tarfile
D=Path(__file__).resolve().parent
ROOT=D.parents[1]
sys.path[:0]=[str(ROOT/'transfer'),str(ROOT/'recheck'),str(D.parent)]
from functions import RESULT,sha
sys.path.insert(0,str(ROOT/'recheck'))
from prepare import cohort
from common import read,save
from test_scope import projection
from pools import pools


def mapping(folder):
    fresh,_=cohort(folder)
    rows=[(t,[x[0] for x in z]) for _,t,z in fresh]
    for path in sorted((ROOT/'prospect/inputs').glob('external*.gz')):
        for _,_,t,z in read(path):
            rows.append((t,[x[0] for x in z[8:]+z[:8]]))
    return rows


def write(path,rows):
    with path.open('wb') as b,gzip.GzipFile(filename='',mode='wb',fileobj=b,mtime=0) as f:
        for row in rows:
            f.write((json.dumps(row,separators=(',',':'))+'\n').encode())


def run(folder,index):
    tests=json.load(gzip.open(index))
    views=json.loads((folder/'views25.json').read_bytes())
    rows=mapping(folder)
    old=list(read('transfer/function.gz'))
    assert [t for t,_ in rows]==[t for t,_ in old]
    assert {k for t,z in rows for k in z}==views.keys()
    wanted={}
    reasons={}
    for t,z in rows:
        modes,why=projection(tests[t])
        reasons[t]='+'.join(sorted(why))
        for k in z:
            fix,p,*_=views[k]
            assert not set(fix).intersection(p)
            wanted[k]=[s.intersection(p) for s in modes]+[set(p)]
            assert all(a<=b for a,b in zip(wanted[k],wanted[k][1:]))
    sig={k:[[len(s),0] for s in modes] for k,modes in wanted.items()}
    print(len(rows),len(sig),flush=True)
    for tag in ['combo2','iter2']:
        with tarfile.open(folder/tag/'rewards.tar.gz','r|gz') as z:
            for m in z:
                suffix='_rewards.json'
                if not m.name.endswith(suffix):continue
                k=sha(m.name[:-len(suffix)])
                if k not in wanted or not wanted[k][-1]:continue
                seen={}
                for status,test in RESULT.findall(json.load(z.extractfile(m)).get('output') or ''):
                    h=sha(test.strip())[:20]
                    seen[h]=min(seen.get(h,1),int(status=='PASSED'))
                for j,s in enumerate(wanted[k]):
                    if not s:continue
                    sig[k][j][1]=-1 if any(seen.get(h)==0 for h in s) else int(all(seen.get(h)==1 for h in s))
        print(tag,flush=True)
    names=['function','scope','imports','old']
    for i,name in enumerate(names):
        out=[[t,[sig[k][i] for k in z]] for t,z in rows]
        if not i:
            assert out==old
        elif i==3:
            restored=dict(out)
            for batch,_,t,z in pools():
                if batch!='26':assert [v for n,v in restored[t]]==[x[3] for x in z]
        elif i!=3:write(D/(name+'.gz'),out)
    keep={x['task']:x for x in csv.DictReader((ROOT/'transfer/tasks.csv').open())}
    audit=[]
    for t,z in rows:
        if t not in keep:continue
        rec=keep[t]
        counts={name:sig[z[0]][i][0] for i,name in enumerate(names)}
        assert all(len({sig[k][i][0] for k in z})==1 for i in range(len(names)))
        assert all(int(rec[n])==counts[n] for n in ['old','function'])
        audit.append(dict(task=t,**counts,tags=reasons[t]))
    assert len(audit)==1124
    save('provenance/coverage.csv',audit)
    print({n:sum(bool(x[n]) for x in audit) for n in names})


if __name__=='__main__':run(*map(Path,sys.argv[1:]))
