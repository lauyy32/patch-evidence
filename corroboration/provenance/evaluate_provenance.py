"""Score frozen static kernels with matching archive access for every method."""
import csv,sys,json,gzip
from pathlib import Path
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent))
from common import read,save,scores,pick,paired,ROOT
from pools import pools

methods=['ao','ptv','ht','j','microJ','omit','cover','first']
modes=['static','function','scope','imports','old']


def effect(rows,a,b,**names):
    x=[r[a] for r in rows]
    y=[r[b] for r in rows]
    return dict(**names,n=len(rows),repos=len({r['repo'] for r in rows}),
        passed=sum(x),other=sum(y),wins=sum(i>j for i,j in zip(x,y)),
        losses=sum(i<j for i,j in zip(x,y)),**paired([(r['repo'],r[a]-r[b]) for r in rows]))


def run():
    cov={r['task']:r for r in csv.DictReader((D/'coverage.csv').open())}
    retained={m:dict(read(D/(m+'.gz'))) for m in ['scope','imports']}
    positions=[]
    for src,repo,t,z in pools():
        if src=='26':continue
        counts=cov[t]
        assert all(len(retained[m][t])==len(z) and all(i==int(counts[m]) for i,_ in retained[m][t]) for m in retained)
        view={m:[s for _,s in v[t]] for m,v in retained.items()}
        view.update(static=[0]*len(z),function=[x[5] for x in z],old=[x[3] for x in z])
        sc=scores({i:x[2] for i,x in enumerate(z) if x[1]})
        for name in modes:
            levels=view[name]
            n=int(counts[name]) if name!='static' else 0
            assert n or not any(levels)
            row=dict(source=src,repo=repo,task=t,mode=name,items=n,
                     measured=int(any(levels[i] for i in sc)),
                     distinguishes=int(len({levels[i] for i in sc})>1))
            for method in methods:
                w=pick(sc,method,levels)
                row[method]=int(w>=0 and z[w][4])
                if method=='ao':
                    order=sorted(sc,key=lambda i:-round(sc[i][method],12))
                    readout=[]
                    if n:
                        for i in order:
                            readout.append(i)
                            if levels[i]==1:break
                    assert w==max(readout or order,key=lambda i:levels[i],default=-1)
                    row.update(index=w,checks=len(readout),all_valid=len(order))
            positions.append(row)
    assert len(positions)==1124*len(modes)
    save('provenance/positions.csv',positions)
    totals=[];effects=[];changes=[]
    for mode in modes:
        rows=[r for r in positions if r['mode']==mode]
        assert len({r['repo'] for r in rows})==719 and len({r['task'] for r in rows})==1124
        for batch in ['all','24','25','restored']:
            s=[r for r in rows if batch in ('all',r['source']) or
               (batch=='restored' and int(cov[r['task']]['imports']) and not int(cov[r['task']]['function']))]
            fields=['measured','distinguishes','checks','all_valid']+methods
            row=dict(mode=mode,batch=batch,n=len(s),repos=len({r['repo'] for r in s}),
                     covered=sum(r['items']>0 for r in s),
                     **{k:sum(r[k] for r in s) for k in fields})
            totals.append(row)
            if batch=='all':
                print(row,flush=True)
                for method in methods[1:]:
                    effects.append(effect(s,'ao',method,mode=mode,base=method))
            if mode in retained:
                for method in ('ao','ptv'):
                    for previous in ['function','static']:
                        base={r['task']:r for r in positions if r['mode']==previous}
                        pairs=[dict(repo=r['repo'],a=r[method],b=base[r['task']][method]) for r in s]
                        changes.append(effect(pairs,'a','b',mode=mode,batch=batch,method=method,base=previous))
    assert [r['ptv'] for r in totals if r['batch']=='all' and r['mode'] in ('static','function','old')]==[635,688,731]
    indexed={(x['task'],x['mode']):x for x in positions}
    def stratum(t):
        c=cov[t]
        if int(c['function']):return 'previous'
        if int(c['scope']):return 'scope'
        if int(c['imports']):return 'import_only'
        if int(c['old']):return 'no_match'
        return 'no_regression'
    mechanism=[]
    for group in ('previous','scope','import_only','no_match','no_regression'):
        pairs=[(indexed[t,'function'],indexed[t,'imports']) for t in cov if stratum(t)==group]
        mechanism.append(dict(group=group,n=len(pairs),repos=len({a['repo'] for a,b in pairs}),
            more_tests=sum(a['items']<b['items'] for a,b in pairs),
            measured=sum(b['measured'] for a,b in pairs),
            distinguishes=sum(b['distinguishes'] for a,b in pairs),
            switches=sum(a['index']!=b['index'] for a,b in pairs),
            wins=sum(a['ao']<b['ao'] for a,b in pairs),losses=sum(a['ao']>b['ao'] for a,b in pairs),
            wins_both=sum(a['ao']<b['ao'] and a['ptv']<b['ptv'] for a,b in pairs)))
    save('provenance/mechanism.csv',mechanism)
    save('provenance/totals.csv',totals)
    save('provenance/effects.csv',effects)
    save('provenance/changes.csv',changes)


if __name__=='__main__':run()
