"""Secondary aggregation with explicit, disjoint cohort membership."""
import csv,json,gzip
import numpy as np
from rank26 import D,write
from stats24 import stats
from extension import predict
from evaluate import collect
from select25 import scores

def read(p):
    with p.open() as f:return list(csv.DictReader(f))

def ordinary():
    labels=dict(map(json.loads,gzip.open(D/'extra_y.gz')))
    data=[]
    for stage in ['prior','fresh']:
        for r,t,z,y in collect(stage):
            s=scores(z)
            row=dict(repo=r,task=t,stage=stage)
            for view in ['static','old']:
                for method in ['ptv','omit','j','ht','microJ','cos','cover','first']:
                    p=max(s,key=lambda i:(z[i][4] if view=='old' else 0,round(s[i][method],12)),default=-1)
                    row[view+'_'+method]=int(p>=0 and y[p][0])
            data.append(row)
    for item in predict():
        t=item['task']
        row=dict(repo=item['repo'],task=t,stage='extra')
        for k,v in item.items():
            if k not in ('repo','task'):row[k]=int(v>=0 and labels[t][v])
        data.append(row)
    assert len(data)==1231 and len({a['repo'] for a in data})==810
    out=[]
    for stage,g in [('all',data),('smaller',[a for a in data if a['stage']!='prior'])]:
        calc=stats([a['repo'] for a in g])
        for view in ['static','old']:
            def vals(key):return [100*a[view+'_'+key] for a in g]
            a=vals('ptv')
            for base in ['omit','j','ht','microJ','cos','cover','first']:
                b=vals(base)
                out.append(dict(stage=stage,view=view,baseline=base,passed=sum(a)//100,other=sum(b)//100,
                       wins=sum(x>y for x,y in zip(a,b)),losses=sum(x<y for x,y in zip(a,b)),**calc(a,b)))
    write(D/'aggregate.csv',out)
    write(D/'positions.csv',data)

def safety():
    # Different verification gates. Keep the regimes separate in the main test.
    out=[]
    groups=[read(D/'by_project.csv'),read(D.parent/'recheck/triage_projects.csv')]
    for pct in ['10','20','30']:
        for strategy in ['policy','peer','cross']:
            for base in ['agents','count','omit']:
                v=[]
                for j,rows in enumerate(groups):
                    method=('ptv' if not j else 'peer') if strategy=='policy' else strategy
                    def extract(k):return {a['project']:a for a in rows if a['pct']==pct and a['method']==k}
                    alt=extract(base)
                    for project,a in sorted(extract(method).items()):
                        b=alt[project]
                        field='intercepted' if j else 'caught'
                        err='errors' if j else 'wrong'
                        assert a['manual' if not j else 'review']==b['manual' if not j else 'review']
                        v.append((project,int(a['n'])-int(a['review' if j else 'manual']),
                            int(a[err])-int(a[field]),int(a[err])-int(b[field]),
                            float(a['mean_ties'])-float(b['mean_ties'])))
                assert len(v)==len({x[0] for x in v})==19
                size=np.asarray([x[1] for x in v])
                cnt=np.random.default_rng(2401).multinomial(19,[1/19]*19,size=10000)
                for mode in ['key','expectation']:
                    diff=np.array([x[3]-x[2] if mode=='key' else x[4] for x in v])
                    lo,hi=np.percentile(100*(cnt@diff)/(cnt@size),[2.5,97.5])
                    out.append(dict(pct=pct,strategy=strategy,baseline=base,ties=mode,n=size.sum(),
                        wrong_fixed=sum(x[2] for x in v),other_fixed=sum(x[3] for x in v),
                        saved=round(diff.sum(),4),delta=round(100*diff.sum()/size.sum(),4),
                        lo=round(lo,4),hi=round(hi,4),loo=round(100*min((diff.sum()-diff)/(size.sum()-size)),4),
                        win=sum(diff>0),loss=sum(diff<0)))
    write(D/'combined_safety.csv',out)
if __name__=='__main__':
    safety()
    ordinary()
