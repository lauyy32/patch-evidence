"""Post-lock attribution. Test the complete-case explanation and query ceiling.
Reproduce summary separately from the original, unchanged choices.
"""
from stats24 import *
import csv,gzip,json,sys
from collections import Counter


def export(folder):
    from policy import load
    clock={k:(tuple(f),tuple(p)) for path in folder.glob('clock*.gz')
           for k,dt,f,p in map(json.loads,gzip.open(path))}
    masks=[]
    for sp,r,t,z in load(folder/'external_inputs.gz'):
        specs={clock[k] for k,*_ in z}
        assert all(not set(f)&set(p) for f,p in specs)
        masks.append(dict(task=t,configs=len(specs),
              ceilings=''.join(str(2*(len(f)>1)+int(bool(p))) for f,p in [clock[k] for k,*_ in z])))
    write('ceilings.csv',masks)


def explain():
    masks={x['task']:x for x in csv.DictReader((HERE/'ceilings.csv').open(encoding='utf8'))}
    obs={t:z for t,r,z in map(json.loads,gzip.open(HERE/'outcomes.jsonl.gz'))}
    groups=[]
    counts=Counter()
    comparisons=defaultdict(list)
    for p in csv.DictReader((HERE/'predictions.csv').open(encoding='utf8')):
        t=p['task']
        z=obs[t]
        cap=list(map(int,masks[t]['ceilings']))
        groups.append(p['repo'])
        counts['different_specs']+=int(masks[t]['configs']!='1')
        def winner(a):
            return int(p[a].split('/')[0])
        def status(i):
            q,r=z[i][3:5]
            return -1 if min(q,r)<0 else 2*q+r
        for i in range(16):assert status(i)<=cap[i]
        order=[int(x) for x in p['strong4_all_omit'].split('/')[2].split('.') if x]
        # Ignore distinctions among partial successes to isolate the coverage signal.
        simple=max(order,key=lambda i:np.sign(status(i)),default=-1)
        main=winner('strong4_tier_omit')
        veto=winner('four_omit_shared')
        counts['different_simple']+=int(main!=simple)
        if main!=veto:
            counts['changed']+=1
            counts['old_missing']+=int(z[veto][3:5]==[0,0])
            counts['old_ungraded']+=int(not z[veto][9])
            counts['old_explicit_held']+=int(z[veto][6]!=0)
            counts['old_success']+=z[veto][5]
        def y(i):return z[i][5] if i>=0 else 0
        def h(i):return int(i>=0 and z[i][6]==1)
        def spent(method):return [int(x) for x in p[method].split('/')[2].split('.') if x]
        def lazy():
            if len(order)<=1:return 0
            for n in range(1,len(order)+1):
                if max(status(i) for i in order[:n])>=max([cap[i] for i in order[n:]]+[-1]):
                    assert max(order[:n],key=status)==main
                    return n
        assert max(order,key=status,default=-1)==main
        n=lazy()
        counts['full_checks']+=len(order)
        counts['frozen_checks']+=len(spent('strong4_tier_omit'))
        counts['ceiling_checks']+=n
        comparisons['ceiling_vs_frozen_checks'].append([len(spent('strong4_tier_omit')),n])
        comparisons['tier_vs_sign_pp'].append([100*y(main),100*y(simple)])
        for ctrl in ['best_omit','best_ht','four_omit_shared','strong4_pass_first','four_direct_shared',
                     'fixed_full','reinvest_pairwise']:
            a=winner('reinvest_exact') if ctrl in ('fixed_full','reinvest_pairwise') else main
            b=winner(ctrl)
            if min(a,b)>=0 and z[a][6] and z[b][6]:
                comparisons['observed_pass_'+ctrl].append([100*y(a),100*y(b),p['repo']])
                comparisons['observed_held_'+ctrl].append([100*h(a),100*h(b),p['repo']])
            if masks[t]['configs']=='1':
                comparisons['aligned_held_'+ctrl].append([100*h(a),100*h(b),p['repo']])
            if ctrl in ('fixed_full','reinvest_pairwise') and y(a)>y(b):
                counts['explicit_negative_'+ctrl]+=int(status(b)<0)
    out=[]
    for k,values in comparisons.items():
        repos=groups if len(values[0])==2 else [v[2] for v in values]
        out.append(dict(comparison=k,**stats(repos)([v[0] for v in values],[v[1] for v in values])))
    write('attribution.csv',out)
    (HERE/'audit.json').write_bytes((json.dumps(counts,indent=2,sort_keys=True)+'\n').encode())
    print(counts)


if __name__=='__main__':
    if len(sys.argv)>1:export(Path(sys.argv[1]))
    explain()
