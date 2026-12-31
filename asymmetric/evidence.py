"""R19 observations, R20 pools and natural subset audit. No test generation."""
from itertools import combinations, product
from collections import defaultdict, Counter
import csv
import gzip
import json
import sys
import zipfile
import numpy as np
from replay import ROOT, HERE, SPLITS, read, pair, support
from grade import write, estimate


def check19():
    def load(name):
        return read('witness/'+name+'.json')
    pools,labels,cohort,base,obs,pilot,features = map(load,
        ('pools','labels','cohort','base19','obs','pilot','features'))
    rows = []
    for t in sorted(obs):
        f = {h:set(x) for h,x in features[t].items()}
        def passed(source,c):
            v = source.get(t,{}).get(c['h'])
            return sum(x[0]=='P' for x in v) if v else -1
        def valid(cs):
            return [c for c in cs if c.get('valid',True) and c['h'] in f]
        sh = valid(pools[t]['shadow'])
        applicable = any(x!='P' for x in base[t])
        filtered = [c for c in sh if applicable and passed(pilot,c)>base[t].count('P')] or sh
        for system,candidates in pools[t]['target'].items():
            val = valid(candidates)
            assert val
            scores = {}
            for c in val:
                a = f[c['h']]
                same = [d for d in val if d['t']!=c['t']]
                def mean(ref,b):
                    return sum(float(pair(a,f[d['h']],b)) for d in ref)/max(1,len(ref))
                j,v = mean(same,1),mean(same,.3)
                sj,sv = mean(filtered,1),mean(filtered,.3)
                pc = passed(obs,c) if applicable else 0
                z = dict(j=j,tv=v,exec_j=j,exec_tv=v,exec_size=len(a),
                         all_j=mean(sh,1),all_tv=mean(sh,.3),filter_j=sj,filter_tv=sv,
                         blend_j=sj+.5*j,blend_tv=sv+.5*v,
                         exec_ht=support(a,[f[d['h']] for d in same],1,.3),
                         filter_ht=support(a,[f[d['h']] for d in filtered],1,.3))
                scores[c['t']] = {k:(0 if k in ('j','tv') else pc,round(x,10),-c['i']) for k,x in z.items()}
            rows.append((t,cohort[t]['repo'],{k:int(labels[max(scores,key=lambda h:scores[h][k])]) for k in z}))
    assert len(rows)==643
    return summarize('r19',rows,[('tv','j'),('exec_tv','exec_j'),('exec_size','exec_j'),
        ('exec_ht','exec_j'),('filter_ht','filter_j'),('all_tv','all_j'),('filter_tv','exec_j'),
        ('filter_tv','filter_j'),('filter_tv','all_tv'),('blend_tv','blend_j'),('blend_tv','exec_j')])


def summarize(name, rows, contrasts):
    tasks = sorted(set((t,r) for t,r,_ in rows))
    compare = estimate([r for t,r in tasks])
    def vals(k):
        return np.array([y[k] for _,_,y in rows])
    def means(k):
        return [100*np.mean([y[k] for t,_,y in rows if t==q]) for q,_ in tasks]
    return [dict(study=name,method=a,control=b,hits=sum(vals(a)),baseline=sum(vals(b)),
                 pools=len(rows),**compare(means(a),means(b)),
                 fixes=sum(vals(a)>vals(b)),harms=sum(vals(a)<vals(b))) for a,b in contrasts]


def pools20(name):
    def table(tag):
        with gzip.open(ROOT/'selection'/(name+tag+'.csv.gz'),'rt',encoding='utf8') as f:
            return list(csv.DictReader(f))
    y = {r['id']:int(r['resolved']) for r in table('_y')}
    pools = defaultdict(list)
    for r in table(''):
        pools[r['task'],r['system']].append((r,y[r['id']]))
    return pools


def check20():
    rows = []
    data = pools20('test')
    with open(ROOT/'selection/predictions.csv',encoding='utf8') as f:
        for p in csv.DictReader(f):
            t = p['task']
            group = data[t,p['system']]
            def score(r):
                return -.5*float(r['omit_out_edit'])-.5*float(r['omit_out_new'])-.15*float(r['unique_out_edit'])
            lookup = {r['run']:y for r,y in group}
            out = {k:lookup[p[k]] for k in ('medoid','local_edits','consensus','panel','panel_sim','full')}
            for name,fn in [('mix',score),('omit',lambda r:-float(r['omit_out_edit']))]:
                out[name] = max(group,key=lambda a:(round(fn(a[0]),10),float(a[0]['sim_in_edit']),-int(a[0]['run'])))[1]
            rows.append((t,group[0][0]['repo'],out))
    assert len(rows)==len(data)==1295
    return summarize('r20',rows,[('mix',k) for k in out if k!='mix'])


def audit():
    data = pools20('dev')
    feats = [k for k in next(iter(data.values()))[0][0] if k.startswith(('log_','shape_'))]
    feats += ['sim_in_edit','sim_out_edit','omit_out_edit']
    tab = defaultdict(list)
    for (task,_),group in data.items():
        tab[task].extend(group)
    def mixed(group):
        return product([r for r,y in group if y],[r for r,y in group if not y])
    pairs = [(a,b) for group in data.values() for a,b in mixed(group)]
    checks = {'dev_rows':sum(map(len,data.values())),'mixed':len(pairs)}
    checks['auc'] = {k:np.mean([.5+.5*np.sign(float(a[k])-float(b[k])) for a,b in pairs]) for k in feats}
    checks['size'] = {}
    for name,g in [('same',data),('task',tab),('different',tab)]:
        d = Counter(int(np.sign(float(a['shape_size'])-float(b['shape_size'])))
                    for group in g.values() for a,b in mixed(group)
                    if name!='different' or a['system']!=b['system'])
        checks['size'][name] = [d[1],d[-1],d[0]]
    for split in SPLITS:
        slots = read('arbitration/'+split+'_slots.gz')
        atoms = read('open_vote/'+split+'.gz')
        d = Counter()
        for t,v in slots.items():
            for i,j in combinations([q for q,ok in enumerate(v['valid']) if ok],2):
                if v['y'][i]==v['y'][j] or i//5 != j//5:
                    continue
                if not v['y'][i]:
                    i,j = j,i
                a,b = set(atoms[t][i]),set(atoms[t][j])
                d['mixed'] += 1
                d['larger'] += int(len(a)>len(b))
                d['smaller'] += int(len(a)<len(b))
                if a>b or a<b:
                    d['pass_superset' if a>b else 'pass_subset'] += 1
                    if a and b:
                        d['nonempty_pass_superset' if a>b else 'nonempty_pass_subset'] += 1
        checks[split] = d
    if len(sys.argv)>1:
        with zipfile.ZipFile(sys.argv[1]) as z:
            ce = json.loads(z.read(next(n for n in z.namelist() if n.endswith('candidate-edits.json'))))
        def project(arm):
            return {(h['file'],x) for h in arm['hunks'] for x in h['changes']}
        cs = [(project(r['complete']),project(r['support'])) for r in ce]
        print('RENE',len(cs),sum(s<c for c,s in cs),np.mean(
            [[float(pair(c,s,1)),float(pair(c,s)),float(pair(s,c))] for c,s in cs],axis=0))
    (HERE/'diagnosis.json').write_bytes((json.dumps(checks,indent=2,sort_keys=True)+'\n').encode())


if __name__=='__main__':
    audit()
    write('archives.csv',check19()+check20())
