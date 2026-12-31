"""Supplementary, unused projects of the same ordinary archive. Static first."""
import sys,json,csv,gzip,hashlib
from collections import defaultdict
from pathlib import Path
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'prospect'))
sys.path.insert(0,str(D.parent/'recheck'))
from canonical import canonical,old_keys
from select25 import scores
sys.path.insert(0,str(D.parent/'recheck'))
from prepare import save,project
from stats24 import write,stats

def build(folder):
    avoid=old_keys()|{x['repo'] for x in csv.DictReader(open(D/'tasks.csv'))}
    for f in (D.parent/'prospect/inputs').glob('*.gz'):
        for sp,r,t,z in map(json.loads,gzip.open(f)):avoid.add(canonical(r,t)[0])
    tails={k.split('/')[-1] for k in avoid}
    groups=defaultdict(lambda:defaultdict(list))
    for f in sorted(folder.glob('*-0*.gz')):
        for sp,r,t,b,s,k,ix,ok,e,x in map(json.loads,gzip.open(f)):
            repo,num=canonical(r,t)
            if repo.split('/')[-1] in tails:continue
            groups['/' not in r,t,b,repo,num][s].append([ix,k,ok,e])
    views={}
    for f in sorted(folder.glob('clock_*.gz')):
        for k,dt,f2,p in map(json.loads,gzip.open(f)):views[k]=[f2,p,p,0]
    items=[]
    seen=set()
    for (_,t,b,r,num),g in sorted(groups.items()):
        if (r,num) in seen:continue
        seen.add((r,num))
        local={}
        z=[]
        for s in ['combo2','iter2']:
            for ix,k,ok,e in sorted(g[s])[:8]:
                z.append([int(s=='combo2'),ok,[local.setdefault(a,len(local)) for a in e],k])
        if len(z)>=2:items.append([r,t,z])
    views={x[3]:views[x[3]] for _,_,z in items for x in z}
    assert not set(views).intersection(json.loads((folder/'views25.json').read_bytes()))
    return items,views

def predict():
    rows=[]
    for r,t,z in map(json.loads,gzip.open(D/'extra.gz')):
        s=scores(z)
        row=dict(repo=r,task=t)
        for method in ['ptv','omit','j','ht','cover','microJ','first','cos']:
            for view in ['static','old']:
                row[view+'_'+method]=max(s,key=lambda i:(z[i][3] if view=='old' else 0,
                                                           round(s[i][method],12)),default=-1)
        rows.append(row)
    return rows

def main(folder,mode):
    items,views=build(folder)
    if mode=='inputs':
        checks=project(folder,views,False)
        save(D/'extra.gz',[[r,t,[[*x[:3],checks.get(x[3],[0])[0]] for x in z]] for r,t,z in items])
        write(D/'extra_lock.csv',predict())
        print(len(items),len(set(r for r,t,z in items)))
    elif mode=='grade':
        assert list(csv.DictReader(open(D/'extra_lock.csv')))==[{k:str(v) for k,v in a.items()} for a in predict()]
        y=project(folder,views,True)
        save(D/'extra_y.gz',[[t,[y.get(x[3],[0])[0] for x in z]] for r,t,z in items])

def analyze():
    rows=predict()
    assert list(csv.DictReader(open(D/'extra_lock.csv')))==[{k:str(v) for k,v in a.items()} for a in rows]
    y=dict(map(json.loads,gzip.open(D/'extra_y.gz')))
    calc=stats([r['repo'] for r in rows])
    results=[]
    for mode in ['static','old']:
        def solved(name):
            return [100*y[r['task']][r[mode+'_'+name]] if r[mode+'_'+name]>=0 else 0 for r in rows]
        a=solved('ptv')
        for name in ['omit','ht','j','microJ','cos','cover','first']:
            b=solved(name)
            results.append(dict(view=mode,baseline=name,ptv=sum(a)//100,other=sum(b)//100,
                wins=sum(i>j for i,j in zip(a,b)),losses=sum(i<j for i,j in zip(a,b)),**calc(a,b)))
    write(D/'extra_effects.csv',results)

if __name__=='__main__':
    if len(sys.argv)>1:main(Path(sys.argv[1]),sys.argv[2])
    else:analyze()
