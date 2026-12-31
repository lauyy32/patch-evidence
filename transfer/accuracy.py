"""Separate frozen scores, retrospective pooling and mechanism diagnoses."""
from pathlib import Path
import sys,json,gzip,csv
import numpy as np
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'recheck'))
from evaluate import collect,stats,write,slates
from select25 import scores
from budget import route

def compare(data,idx,base,method,out,**tags):
    a=np.asarray([p[method] for p in data])
    b=np.asarray([p[base] for p in data])
    out.append(dict(**tags,method=method,baseline=base,passed=int(sum(a)),other=int(sum(b)),
                  wins=int(sum(a>b)),losses=int(sum(a<b)),**idx(a*100,b*100)))

def score():
    func=dict(map(json.loads,gzip.open(D/'function.gz')))
    rows=[];adaptive=[];info=[];disagreements=[]
    for source in ['prior','fresh']:
        for r,t,z,y in collect(source):
            assert len(z)==len(func[t])
            for x,(n,sign) in zip(z,func[t]):
                assert n<=x[7]
                x.append(sign)
            a=[i for i,x in enumerate(z) if x[0]]
            b=[i for i,x in enumerate(z) if not x[0]]
            mean=np.mean([len(x[2]) for x in z if x[1]])
            info.append(dict(source=source,repo=r,task=t,pool=len(z),atoms=round(mean,4),
                  combo=np.mean([y[i][0] for i in a]),iter=np.mean([y[i][0] for i in b]),
                  old=z[0][7],clean=z[0][8],function=func[t][0][0]))
            for arm,ids in slates(z).items():
                if arm=='four':continue
                group=[z[i] for i in ids]
                sc=scores(group)
                for mode,k in [('old',4),('function',9),('clean',5),('static',None)]:
                    row=dict(source=source,repo=r,task=t,mode=mode,arm=arm)
                    picks={}
                    for name in ('ptv','omit','ht','cover','j','microJ','cos','first'):
                        order=sorted(sc,key=lambda i:-round(sc[i][name],12))
                        pick=max(order,key=lambda i:group[i][k] if k else 0,default=-1)
                        picks[name]=ids[pick] if pick>=0 else -1
                        row[name]=y[ids[pick]][0] if pick>=0 else 0
                        if name=='ptv':
                            seen=[]
                            for i in order:
                                if k is None or (k==9 and all(n==0 for n,_ in func[t])):break
                                seen.append(i)
                                if group[i][k]==1:break
                            assert pick==max(seen or order,key=lambda i:group[i][k] if k else 0,default=-1)
                            row['checks']=len(seen)
                            row['all_checks']=len(order)
                            row['held']=int(pick>=0 and y[ids[pick]][1]==1)
                    if arm=='mix' and mode=='old' and row['ht']!=row['j']:
                        disagreements.append(dict(source=source,task=t,j_win=row['j'],
                            ht_size=len(z[picks['ht']][2]),j_size=len(z[picks['j']][2])))
                    rows.append(row)
            for mode,k in [('old',4),('function',9),('clean',5)]:
                row=dict(source=source,mode=mode,repo=r,task=t)
                for key,rule,kind in [('adaptive','supported','ptv'),('full','full','ptv'),('base','full','ht'),('pass','pass','ptv')]:
                    p,n,checks=route(z[:len(a)],kind,rule,k)
                    row[key]=y[p][0] if p>=0 else 0
                    row[key+'_length']=sum(x[3] for x in z[:n])
                    row[key+'_mask']=sum(x[6] for x in z[:n])
                    row[key+'_queries']=len(checks)
                adaptive.append(row)
    assert len(set(i['repo'] for i in info))==719 and len(info)==1124
    write(D/'tasks.csv',info);write(D/'disagreements.csv',disagreements)
    effects=[];summary=[];budget=[];slices=[]
    for batch in ['prior','fresh','pooled']:
        idx=[i for i in info if i['source']==batch or batch=='pooled']
        calc=stats([i['repo'] for i in idx])
        for arm in ('mix','balanced','strong'):
            for mode in ('static','clean','function','old'):
                group=[p for p in rows if (batch=='pooled' or p['source']==batch) and p['mode']==mode and p['arm']==arm]
                assert [p['task'] for p in group]==[i['task'] for i in idx]
                summary.append(dict(batch=batch,arm=arm,mode=mode,n=len(idx),**{
                    name:sum(r[name] for r in group) for name in ('ptv','ht','omit','j','first','cover','microJ','cos','held','checks','all_checks')}))
                for base in ('omit','ht','j','cover','microJ','cos','first'):
                    compare(group,calc,base,'ptv',effects,batch=batch,arm=arm,mode=mode)
                if batch=='pooled' and arm=='mix' and mode=='old':
                    for key in ('atoms','combo'):
                        cut=np.median([i[key] for i in idx])
                        for low in (True,False):
                            sub=[g for g,i in zip(group,idx) if (i[key]<=cut)==low]
                            view=stats([p['repo'] for p in sub])
                            for alt in ['ptv','ht']:
                                compare(sub,view,'j',alt,slices,field=key,median=round(cut,4),lower=low)
        for mode in ('old','function','clean'):
            g=[p for p in adaptive if (batch=='pooled' or p['source']==batch) and p['mode']==mode]
            for base in ('full','base','pass'):
                def total(key):return sum(r[key] for r in g)
                compare(g,calc,base,'adaptive',budget,batch=batch,mode=mode,
                    tokens=total('adaptive_length'),other_length=total(base+'_length'),
                    savings=round(100*(1-total('adaptive_length')/total(base+'_length')),4),
                    mask_savings=round(100*(1-total('adaptive_mask')/total(base+'_mask')),4),
                    queries=total('adaptive_queries'),other_queries=total(base+'_queries'))
    write(D/'effects.csv',effects);write(D/'totals.csv',summary);write(D/'adaptive.csv',budget)
    write(D/'slices.csv',slices)
if __name__=='__main__':score()
