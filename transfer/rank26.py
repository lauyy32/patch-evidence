"""Rank first, without any post outcomes. Every row gets a deterministic tie break."""
from pathlib import Path
import sys,json,hashlib
from collections import defaultdict
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'recheck'))
from approval import support,write
def inputs():
    by=defaultdict(list)
    for r,t,k,a,f,n,atoms in json.loads((D/'inputs.json').read_bytes()):
        by[r,t].append(dict(agent=a,key=k,model=f,atoms=set(atoms),votes=3))
    return by

def rank():
    pools=defaultdict(list)
    for (r,t),g in sorted(inputs().items()):
        systems=sorted({a['agent'] for a in g})
        for a,v in zip(g,support(g)):
            x=a['atoms']
            def tv(y):return len(x&y)/max(1,len(y)+.3*len(x-y))
            best=[max(tv(q['atoms']) for q in g if q['agent']==s) for s in systems if s!=a['agent']]
            mean=sum(best)/max(1,len(best))
            n=len(systems)
            values=dict(peer=(n,v['cross']),agents=n,count=len(g),random=0,omit=v['omit'],
                cross=v['cross'],ptv=v['ptv'],independent=(n,mean),maximum=mean,
                sources=len({(z['agent'],z['model']) for z in g}))
            pools[r].append((a['key'],t,values))
    result=[]
    for r,g in sorted(pools.items()):
        rows={k:dict(repo=r,task=t,id=k) for k,t,_ in g}
        for name in g[0][2]:
            seen={}
            for i,(k,t,s) in enumerate(sorted(g,key=lambda x:(x[2][name],x[0]))):
                rows[k][name]=i
                rows[k][name+'_block']=seen.setdefault(s[name],i)
        result.extend(rows[k] for k in sorted(rows))
    return result

if __name__=='__main__':
    result=rank()
    write(D/'queue.csv',result)
    h=hashlib.sha256((D/'queue.csv').read_bytes()).hexdigest()
    print(len(result),len(inputs()),h)
    pin=D/'lock.txt'
    if pin.exists():assert pin.read_text().strip()==h
    else:pin.write_bytes((h+'\n').encode())
