"""Grade the locked slate policies. No tuning or re-fitting in grade()."""
import json,sys,csv,hashlib,shutil
from collections import defaultdict
from run import ROOT,load,dump,ordered,labels,material,design,mixed,SHARED,SPRING,PAID,Path,np

TAGS=('multi','reserve','overlap','paid')
def project(src,out):
    for f,h in json.loads((ROOT/'predictions.lock').read_bytes()).items():
        path=(ROOT if f.endswith('.py') else src)/f
        assert hashlib.sha256(path.read_bytes()).hexdigest()==h
    for tag in TAGS:
        paid=tag=='paid'
        g='spring' if paid else tag
        names=PAID if paid else SHARED
        ys=load(src/(g+'_y.gz'))
        raw=load(src/(g+'.gz'))
        items={}
        for k,t in raw.items():
            slots=ordered(t,names)
            ev=material(t,names)
            items[k]=dict(y=labels(t,names,ys).tolist(),valid=ev[0].tolist(),
                tokens=[z[1][1] for z in slots],usd=[z[1][0] for z in slots] if paid else None,
                sim=ev[2][:,:,0][np.triu_indices(40,1)].tolist() if paid else None)
        dump(out/(tag+'_slots.gz'),items)
        shutil.copyfile(src/(tag+'_pred.gz'),out/(tag+'_pred.gz'))

def results(t,p,paid):
    y=np.array(t['y'])
    ok=np.array(t['valid'])
    token=np.array(t['tokens'],float)
    assert len(y)==40 and np.isfinite(token).all()
    usd=np.array(t['usd'] if paid else [0.]*40)
    if paid:
        assert (usd>0).all()
        sim=np.zeros((40,40))
        sim[np.triu_indices(40,1)]=t['sim']
        sim+=sim.T.copy()
    idx=design(8)
    mix=mixed(np.argsort(-np.array(p['history']),kind='stable'))
    out={}
    for name,(ids,choices) in p['table'].items():
        ids=np.array(ids)
        choices=np.array(choices)
        stop=ids<0
        pool=(mix if name.startswith('mix_') else idx)[np.where(stop,-ids-1,ids)]
        keep=np.arange(5)[None,:]<(5-stop[:,None])
        assert (keep[np.arange(len(pool)),choices]).all()
        pos=pool[np.arange(len(pool)),choices]
        trial=y[pos]
        cost=(usd[pool]*keep).sum(1)
        assert (ok[pos]|~(ok[pool]&keep).any(1)).all() or name in ('all_incumbent','all_accepted_vote','all_revote')
        clipped=trial.copy()
        if paid:
            for i in np.where(cost>10)[0]:
                done=pool[i][(usd[pool[i]].cumsum()<=10)&keep[i]]
                avail=done[ok[done]]
                clipped[i]=0 if not len(avail) else y[avail[np.argmax(sim[np.ix_(avail,avail)].sum(1).round(10))]]
        out[name]=[trial,clipped,cost,(token[pool]*keep).sum(1),keep.sum(1),
                   (y[pool]*keep).max(1),(cost>10).astype(int),pos]
    return out

def boot(repos):
    r,id=np.unique(repos,return_inverse=True)
    rng=np.random.default_rng(2101)
    counts=rng.multinomial(len(r),np.full(len(r),1/len(r)),size=10000)
    x=counts[:,id].astype(float)
    x/=x.sum(1,keepdims=True)
    def calc(d):
        by=np.bincount(id,d)
        n=np.bincount(id)
        lo,hi=np.quantile(x@d,[.025,.975])
        return dict(delta=d.mean(),lo=lo,hi=hi,positive=sum(by>1e-10),negative=sum(by< -1e-10),
                    tied=sum(abs(by)<=1e-10),loo_min=min((d.sum()-by)/(len(d)-n)))
    return calc

def write(path,rows):
    with path.open('w',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)

def grade(root):
    scores=[]; effects=[]; issues=[]; byrepo=[]
    for tag in TAGS:
        pred=load(root/(tag+'_pred.gz'))
        slots=load(root/(tag+'_slots.gz'))
        assert pred.keys()==slots.keys()
        repos=[p['repo'] for p in pred.values()]
        calc=boot(repos)
        res=[results(slots[k],p,tag=='paid') for k,p in pred.items()]
        names=list(res[0])
        def arr(n,j):
            return np.stack([r[n][j] for r in res])
        for name in names:
            cols=np.arange(320)
            use=cols//40!=cols%8 if name.startswith('all_') else slice(None)
            mat=np.stack([arr(name,j)[:,use].mean(1) for j in range(7)],axis=1)
            fields=['rate','cap10','usd','tokens','calls','available','over10']
            if tag!='paid':
                mat=mat[:,[0,3,4,5]]
                fields=['rate','tokens','calls','available']
            scores.append(dict(group=tag,method=name,tasks=len(res),repos=len(set(repos)),
                         **{k:v for k,v in zip(fields,mat.mean(0))}))
            if name in ('all_cspa','all_direct','all_center','route_cspa','route_direct','repeat_center','mix_center','scalar_direct','fixed_center','repeat_direct','stop'):
                for k,row in zip(pred,mat):
                    issues.append(dict(group=tag,task=k,repo=pred[k]['repo'],method=name,
                                       **dict(zip(fields,row))))
        for left in ('all_cspa','route_cspa','all_direct','repeat_direct','fixed_cspa'):
            for right in names:
                if left==right or left.startswith('all_')!=right.startswith('all_'):continue
                if left in ('all_direct','repeat_direct','fixed_cspa') and right not in ('all_center','all_priority','repeat_center','fixed_center','fixed_direct'):continue
                for j in range(1+int(tag=='paid')):
                    d=arr(left,j)-arr(right,j)
                    if left.startswith('all_'):
                        r=np.arange(320)
                        d=d[:,r//40!=r%8]
                    delta=d.mean(1)
                    effects.append(dict(group=tag,endpoint='cap10' if j else 'rate',left=left,right=right,
                        comparisons=d.size,rescues=int((d==1).sum()),losses=int((d==-1).sum()),**calc(delta)))
                    if j==0 and (left,right) in [('all_cspa','all_direct'),('route_cspa','repeat_center')]:
                        for repo in sorted(set(repos)):
                            v=delta[np.array(repos)==repo]
                            byrepo.append(dict(group=tag,left=left,right=right,repo=repo,tasks=len(v),delta=v.mean()))
    for rows in (scores,issues):
        fields=set().union(*(r.keys() for r in rows))
        for r in rows:
            for key in sorted(fields-r.keys()):r[key]=''
    for name,rows in [('scores',scores),('effects',effects),('tasks',issues),('by_repo',byrepo)]:
        write(root/(name+'.csv'),rows)

if __name__=='__main__':
    if len(sys.argv)>1:project(Path(sys.argv[1]),ROOT)
    grade(ROOT)
