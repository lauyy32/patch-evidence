"""Apply only fresh issue-probe observations, with all budget and failed attempts retained."""
from live import *
from collections import Counter
sys.path.insert(0,str(D.parent/'recheck'))
from select25 import scores
sys.path.insert(0,str(D.parent/'prospect'))
from stats24 import stats,write

def main():
    obs={x['task']:x for x in json.loads((D/'live.json').read_bytes())}
    labs=read('labels');cohort=read('cohort');feats=read('features')
    ledger=[];rows=[];counts=Counter()
    for t,picks in panels():
        g=obs.get(t)
        code,n,m=amplify(t)
        if g:
            assert digest(code)==g['hash'] and n==g['n'] and m==g['new']
            readings=g['observations']
            assert set(readings)=={'base'}|{p['h'] for p in picks if p['valid']}
            counts.update(dict(seconds=g['sec'],jobs=len(readings),new=m,seeds=n,augmented=int(m>0),
                               qualified=int('F' in readings['base']),new_fails_base=int('F' in readings['base'][n:])))
        else:
            assert not code
            readings={}
        pool=[[1,p['valid'],feats[t].get(p['h'],[])] for p in picks]
        sc=scores(pool)
        signs=[readings.get(p['h'],'?'*(n+m)) for p in picks]
        counts.update(dict(candidates=len(picks),valid=len(sc),
                     observed=sum('P' in a or 'F' in a for a in signs),
                     new_observed=sum('P' in a[n:] or 'F' in a[n:] for a in signs),
                     any_disagreement=int(any('P' in a and 'F' in a for a in zip(*signs))),
                     new_disagreement=int(any('P' in a and 'F' in a for a in zip(*(a[n:] for a in signs))))))
        for mode in ['static','seeds','new','combined']:
            def tier(i):
                s={'static':'','seeds':signs[i][:n],'new':signs[i][n:],'combined':signs[i]}[mode]
                if 'F' in s:return -1
                if s and set(s)=={'P'}:return 2
                return int('P' in s)
            row=dict(task=t,repo=cohort[t]['repo'],mode=mode)
            for key in ['first','j','ptv','ht','omit','cover']:
                order=sorted(sc,key=lambda i:-round(sc[i][key],12))
                w=max(order,key=tier,default=-1)
                row[key]=int(w>=0 and labs[picks[w]['t']])
                row[key+'_slot']=w
                if key=='ptv':
                    row['calls']=0
                    row['full']=0
                    if mode!='static' and n and (mode!='new' or m):
                        row['full']=len(order)
                        for i in order:
                            row['calls']+=1
                            if tier(i)==2:break
                        assert w==max(order[:row['calls']],key=tier,default=-1)
            ledger.append(row)
    write(D/'live_choices.csv',ledger)
    print(counts)
    for mode in ('static','seeds','new','combined'):
        g=[r for r in ledger if r['mode']==mode]
        calc=stats([r['repo'] for r in g])
        for key in ['ptv','ht','j','omit','cover','first']:
            for alt in ['static','seeds',mode]:
                if alt!=mode and key!='ptv':continue
                if alt==mode and key=='ptv':continue
                if mode=='static' and alt=='seeds':continue
                base=[r for r in ledger if r['mode']==alt]
                a=[100*r['ptv'] for r in g]
                b=[100*r[key] for r in base]
                rows.append(dict(mode=mode,base_mode=alt,alternative=key,passed=sum(a)//100,other=sum(b)//100,
                             wins=sum(i>j for i,j in zip(a,b)),losses=sum(i<j for i,j in zip(a,b)),
                             calls=sum(r['calls'] for r in g),full=sum(r['full'] for r in g),**calc(a,b)))
    write(D/'live_effects.csv',list({(r['mode'],r['base_mode'],r['alternative']):r for r in rows}.values()))

if __name__=='__main__':main()
