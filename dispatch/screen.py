"""Exploratory, archival membership only. Compare at identical per-project quotas."""
from base import *
def run():
    y={x['id']:int(x['Plausible']) for x in table('admission.csv.gz') if int(x['Compilable'])}
    tasks=defaultdict(list)
    for r,t,k,m,x in load('incidence.gz'):tasks[r,t].append((k,m,set(x)))
    old={x['id']:x for x in table('queue.csv.gz')}
    groups=defaultdict(list);out=[];pred=[]
    for (r,t),z in sorted(tasks.items()):
        sub=[x for x in z if x[0] in y]
        if not sub:continue
        values=scores([x for k,m,x in sub])
        for j,(k,m,x) in enumerate(sub):
            a={p:float(old[k][p]) for p in ('mass','ptmass','ao2','ptv2')}
            a.update({'eligible_'+p:v for p,v in values[j].items()})
            bad=sum(len(x&v)/len(v)*(len(x&v)/len(x))**.3 for q,h,v in z if q not in y and v)
            good=values[j]['mass']
            a.update(purity=(1+good)/(2+good+bad),
               odds=(1+good)**2/(2+good+bad),length=-len(x),large=len(x),
               compile_rate=len(sub)/len(z),density=len(sub),
               duplicate=sum(x==v for q,h,v in sub)-1)
            groups[r].append((k,a))
            pred.append(dict(id=k,**{p:round(v,12) for p,v in a.items()}))
    write('screen_lock.csv.gz',pred)
    for b in [10,20,30]:
        results=[]
        for g,rows in sorted(groups.items()):
            k=b*len(rows)//100
            scores_g={}
            for m in a:
                zz=sorted(rows,key=lambda x:(round(x[1][m],12),x[0]))
                scores_g[m]=sum(1-y[q] for q,f in zz[k:])
            results.append((len(rows)-k,scores_g))
        for m in a:
            terms=[(v[m]-v['odds'],n) for n,v in results]
            out.append(dict(budget=b,method=m,wrong=sum(v[m] for n,v in results),
                    wins=sum(d>0 for d,n in terms),losses=sum(d<0 for d,n in terms),**paired(terms)))
    write('screen.csv',out)
if __name__=='__main__':run()
