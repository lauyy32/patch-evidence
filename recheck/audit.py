"""Independent R24 selector reconstruction and exact review-workload checks."""
from evaluate import P,D,write,gzip,csv,json,stats,Counter
from select25 import scores
import numpy as np

def reproduce():
    repo={x['task']:x['repo'] for x in csv.DictReader(open(P/'identity.csv')) if x['reason']=='keep'}
    ceilings={x['task']:x['ceilings'][0] for x in csv.DictReader(open(P/'ceilings.csv'))}
    frozen={x['task']:x for x in csv.DictReader(open(P/'predictions.csv'))}
    out={t:z for t,r,z in map(json.loads,gzip.open(P/'outcomes.jsonl.gz'))}
    table=[]
    for f in sorted((P/'inputs').glob('external_*.gz')):
        for _,r,t,z in map(json.loads,gzip.open(f)):
            if t not in repo:continue
            row=dict(repo=repo[t],task=t,ceiling=ceilings[t])
            for n,kind,column in [(4,'omit','strong4_tier_omit'),(8,'ht','best_ht'),(8,'ht','best8_tier_ht')]:
                s=scores([[1,x[1],x[2]] for x in z[8:8+n]])
                def rank(i):
                    fix,reg=z[8+i][5]
                    tier=-1 if min(fix,reg)<0 else 2*fix+reg
                    return (0 if column=='best_ht' else tier,round(s[i][kind],12))
                pick=8+max(s,key=rank) if s else -1
                assert pick==int(frozen[t][column].split('/')[0])
                row[column]=out[t][pick][5] if pick>=0 else 0
            table.append(row)
    summary=[]
    for code in ['all','0','1','2','3']:
        v=[r for r in table if code=='all' or r['ceiling']==code]
        calc=stats([r['repo'] for r in v])
        for key in ['best_ht','best8_tier_ht']:
            a,b=([100*r[k] for r in v] for k in ['strong4_tier_omit',key])
            summary.append(dict(ceiling=code,baseline=key,passed=sum(a)//100,other=sum(b)//100,**calc(a,b)))
    write(D/'original.csv',summary)

def workload():
    raw=list(csv.DictReader(open(D/'triage_projects.csv')))
    rows=[]
    for pct in ['10','20','30']:
        def group(k):return [r for r in raw if r['pct']==pct and r['method']==k]
        for alt in ['omit','agents','count','cross']:
            pairs=list(zip(group('peer'),group(alt)))
            assert all(a['project']==b['project'] and a['review']==b['review'] for a,b in pairs)
            delta=np.array([int(a['intercepted'])-int(b['intercepted']) for a,b in pairs])
            size=np.array([int(a['n'])-int(a['review']) for a,b in pairs])
            counts=np.random.default_rng(2401).multinomial(len(pairs),[1/len(pairs)]*len(pairs),size=10000)
            lo,hi=np.percentile(100*(counts@delta)/(counts@size),[2.5,97.5])
            rows.append(dict(pct=pct,baseline=alt,saved=delta.sum(),delta=round(100*delta.sum()/size.sum(),5),
              lo=round(lo,5),hi=round(hi,5),loo=round(min(100*(delta.sum()-delta)/(size.sum()-size)),5),
              wins=sum(delta>0),losses=sum(delta<0)))
    write(D/'workload.csv',rows)
if __name__=='__main__':
    reproduce()
    workload()
