"""Frozen fresh comparison, independent R24 replay and source audit."""
import sys,csv,gzip,json,hashlib
from collections import Counter
from select25 import D,fresh,slates,methods,predictions
sys.path.insert(0,str(D.parent/'prospect'))
from stats24 import stats,write
P=D.parent/'prospect'

def prior():
    keep={x['task']:x['repo'] for x in csv.DictReader(open(P/'identity.csv')) if x['reason']=='keep'}
    data={k:row for k,*row in map(json.loads,gzip.open(D/'prior.gz'))}
    targets={t:z for t,r,z in map(json.loads,gzip.open(P/'outcomes.jsonl.gz'))}
    for f in sorted((P/'inputs').glob('external_*.gz')):
        for _,r,t,z in map(json.loads,gzip.open(f)):
            if t not in keep:continue
            out=[]
            truth=[]
            for i in [*range(8,16),*range(8)]:
                k,valid,e,x,dt,checks=z[i]
                q,old,y,h,_,sec=targets[t][i][3:9]
                assert checks==[q,old] and old==data[k][0]
                out.append([int(i>=8),valid,e,x[18],*data[k]])
                truth.append([y,h,sec])
            yield keep[t],t,out,truth

def collect(source):
    if source=='fresh':
        a=D/'predictions.csv'
        assert hashlib.sha256(a.read_bytes()).hexdigest()==(D/'lock.txt').read_text().strip()
        assert list(csv.DictReader(a.open()))==list(predictions())
        labels=dict(map(json.loads,gzip.open(D/'labels.gz')))
        return [(r,t,z,labels[t]) for r,t,z in fresh()]
    return list(prior())

def run(source):
    tasks=collect(source)
    calc=stats([r for r,t,z,y in tasks])
    values={}
    counts=Counter()
    cost=[]
    for r,t,z,y in tasks:
        counts['any_removed']+=int(any(x[7]!=x[8] for x in z))
        counts['no_clean']+=int(all(x[8]==0 for x in z))
        counts['varied']+=int(len({tuple(x[7:9]) for x in z})>1)
        for name,ids in slates(z).items():
            group=[z[i] for i in ids]
            for kind,ip,checks in methods(group):
                pick=ids[ip] if ip>=0 else -1
                a,b=(y[pick][:2] if pick>=0 else (0,0))
                key=name+'_'+kind
                values.setdefault(key,[]).append([a,int(b==1),pick,len(checks),sum(y[ids[j]][2] for j in checks),
                    sum(int(not y[ids[j]][2]) for j in checks),len(ids),sum(x[3] for x in group),sum(x[6] for x in group),
                    sum(x[1] for x in group),sum(y[j][2] for j in ids if z[j][1])])
    print(source,counts)
    for key,v in values.items():
        n=len(v)
        sums=list(map(sum,zip(*v)))
        cost.append(dict(method=key,n=n,passed=sums[0],held=sums[1],**{name:round(s/n,5) for name,s in zip(
            ['checks','seconds','untimed','generated','length','mask','full_checks','full_seconds'],sums[3:])}))
    write(D/(source+'_summary.csv'),cost)
    effects=[]
    for mode in ['old','clean','static']:
        for arm in ['mix','strong','four','balanced']:
            left=arm+'_'+mode+'_ht'
            right=[arm+'_'+mode+'_'+k for k in ('omit','cover','j','ptv','microJ','cos','first')]
            if arm in ('mix','four'):right+=['strong_'+mode+'_'+k for k in ('ht','omit','first')]
            if arm=='four':right+=['strong_static_ht']
            if mode!='static':right+=[arm+'_static_ht']
            for l,h in [(left,b) for b in right]+([('four_'+mode+'_omit','strong_'+m) for m in ['static_ht',mode+'_first',mode+'_ht']] if arm=='four' else []):
                for c,endpoint in enumerate(['resolved','held']):
                    a=[row[c] for row in values[l]]
                    b=[row[c] for row in values[h]]
                    effects.append(dict(method=l,baseline=h,metric=endpoint,
                        wins=sum(i>j for i,j in zip(a,b)),losses=sum(i<j for i,j in zip(a,b)),
                        **calc([100*i for i in a],[100*i for i in b])))
    write(D/(source+'_effects.csv'),effects)
    # Direct attribution of the old-only vs clean effect and concentration of HT gains
    rows=[]
    for k,(r,t,z,y) in enumerate(tasks):
        row=dict(repo=r,task=t,removed=int(any(x[7]!=x[8] for x in z)),no_clean=int(all(x[8]==0 for x in z)))
        for key in ['mix_old_ht','mix_old_omit','mix_clean_ht','mix_clean_omit','four_old_omit','strong_old_ht','strong_static_ht']:
            p=values[key][k]
            row[key]=p[2]
            row[key+'_pass']=p[0]
        rows.append(row)
    write(D/(source+'_audit.csv'),rows)
    if source=='prior':
        assert [sum(a[0] for a in values[k]) for k in ('mix_old_ht','mix_old_omit','strong_old_ht','four_old_omit','strong_static_ht')]==[604,578,590,568,517]

if __name__=='__main__':
    for src in (sys.argv[1:] or ['prior','fresh']):run(src)
