"""Offline evaluation indices only. Do not load security examples or execute submissions."""
from base import *
import subprocess as sp
REV='88676eb20acfd6dee7678a4614944d3b5f323638'
def git(folder,*args):return ['git','-C',str(folder),'--no-lazy-fetch',*args]
def index(folder,area):
    assert sp.check_output(git(folder,'rev-parse','HEAD')).decode().strip()==REV
    tree=sp.check_output(git(folder,'ls-tree','-r','HEAD:'+area)).decode().splitlines()
    return {p:m.split()[-1] for m,p in (x.split('\t') for x in tree)}
def eligible(p):
    v=p.split('/')
    return len(v)==5 and v[3]=='Candidate_Patches' and v[1] not in ('libtiff','jasper','libxml2') and p.endswith(('.c','.cc','.cpp','.h'))
def extract(folder):
    oldfiles={tuple(p.split('/')[:2]):oid for p,oid in index(folder,'Vul4C-Benchmark').items()
              if '_OLD.' in p and p.endswith(('.c','.h','.cc','.cpp'))}
    groups=defaultdict(list)
    for path,oid in index(folder,'Results').items():
        if eligible(path):
            tool,proj,t,_,name=path.split('/')
            groups[proj,t].append((key(path),tool,oid))
    assert len(groups)==57 and len({r for r,t in groups})==16
    proc=sp.Popen(git(folder,'cat-file','--batch'),stdin=sp.PIPE,stdout=sp.PIPE)
    def read(oid):
        proc.stdin.write((oid+'\n').encode());proc.stdin.flush()
        h,kind,n=proc.stdout.readline().split()
        assert h.decode()==oid and kind==b'blob'
        data=proc.stdout.read(int(n))
        assert proc.stdout.read(1)==b'\n'
        return Counter(s.strip() for s in data.splitlines() if s.strip())
    packed=[]
    for (r,t),items in sorted(groups.items()):
        source=read(oldfiles[r,t]);ids={};cache={}
        for k,tool,oid in sorted(items):
            if oid not in cache:
                after=read(oid);atoms=set()
                for sign,lines in enumerate((source-after,after-source)):
                    for s in lines:
                        words=re.findall(rb'\w+|==|!=|<=|>=|[^\s\w]',s)[:150]
                        tokens=[s]+words+list(zip(words,words[1:]))
                        atoms.update(ids.setdefault((sign,a),len(ids)) for a in tokens)
                cache[oid]=sorted(atoms)
            packed.append([key(r),key(t),k,tool,cache[oid]])
    proc.stdin.close();assert proc.wait()==0
    print(len(packed),sum(not z[-1] for z in packed))
    compact('incidence.gz',packed)
def rank():
    groups=defaultdict(list)
    for r,t,k,tool,x in load('incidence.gz'):groups[r,t].append((k,tool,set(x)))
    out=[]
    for (r,t),rows in sorted(groups.items()):
        votes=scores([x[2] for x in rows]);n=Counter(x[1] for x in rows)
        for (k,a,x),v in zip(rows,votes):
            # Count only one mean endorsement per different tool.
            u=defaultdict(float)
            for j,b,y in rows:
                if b!=a and x and y:
                    h=len(x&y)
                    u[b]+=h/len(y)*(h/len(x))**.3/n[b]
            b=sum(u.values());s=sorted(list(u.values())+[.0,.0])[-2]
            out.append(dict(project=r,task=t,id=k,tool=a,agents=len(n),
                      **{m:round(z,12) for m,z in v.items()},
                      cross=round(b,12),cross2=round(b*s,12),
                      gentle=round(v['mass']+v['ao2'],12)))
    write('queue.csv.gz',out)
if __name__=='__main__':
    if len(sys.argv)>1:extract(Path(sys.argv[1]))
    rank()
