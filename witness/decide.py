"""Pure decisions. No label access. A task is a collection of within-system best-of-n pools."""
from collections import Counter,defaultdict
import re,json,math,hashlib
from pathlib import Path as P
def sha(x):return hashlib.sha256(x if isinstance(x,bytes) else x.encode()).hexdigest()
def load(f):return json.loads(P(f).read_bytes())
def dump(f,x):P(f).write_bytes((json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n').encode())
def extract(diff):
    # Signed words, bigrams & local edit anchors. No generated tests in the representation.
    name=None
    words=set()
    for line in diff.splitlines():
        if line.startswith('diff --git '):name=None
        if line.startswith('+++ b/'):
            file=line[6:].split('\t')[0]
            if file.endswith('.py') and not re.search(r'(^|/)(tests?/|test_)',file):name=file
            continue
        if name is None:continue
        if line.startswith('@@ '):
            words.add((name,'at',line.split(' ')[1].split(',')[0]))
        elif line.startswith(('+','-')) and not line[1:].lstrip().startswith('#'):
            w=re.findall(r'[\w.]+|==|!=|>=|<=|<|>',line[1:])[:100]
            for a in w:words.add((name,line[0],a))
            for a,b in zip(w,w[1:]):words.add((name,line[0],a,b))
    return words
def sim(a,b):
    return len(a&b)/max(1,len(a|b))
def token(x):return set(re.findall('[a-zA-Z_0-9]+',str(x).lower()))
def prepare(k,s,pool,shadow,feats,states,orig,cases):
    ids=[a['h'] for a in pool]
    distance=[[sim(feats[x],feats[y]) for y in ids] for x in ids]
    prior=sorted(range(len(ids)),key=lambda i:(-sum(distance[i]),i))
    j0=prior[0]
    eligible=[j for j,v in enumerate(orig) if v in 'FP']
    red=[j for j in eligible if orig[j]=='F']
    side=[j for j in eligible if orig[j]=='P']
    # Require a base failure even when the method preserves a green neighbour.
    if not red:
        return dict(rank=prior,zero=0,proxy=j0,short=min(prior,key=lambda i:len(feats[ids[i]])),sets={a:[] for a in ['guide','first','random','disperse','split','all']})
    hs=[t['h'] for t in shadow]
    weights={h:[(sim(feats[h],feats[a])+.015)**3 for a in hs] for h in ids}
    # Transfer pilot outcomes to estimate which legal scenarios could disprove the incumbent.
    predicted={};split={};freq={}
    for j in eligible:
        known=[i for i,a in enumerate(hs) if states[a][j]!='?']
        yes=[i for i in known if states[hs[i]][j]=='P']
        freq[j]=(len(yes)+.5)/(len(known)+1)
        split[j]=len(yes)*(len(known)-len(yes))
        predicted[j]=[(sum(weights[h][i] for i in yes)+.01*freq[j])/
                      (sum(weights[h][i] for i in known)+.01) for h in ids]
    best=min(prior,key=lambda i:-sum(predicted[j][i] for j in eligible))
    def contrast(j):
        p=predicted[j]
        return [max(0,p[i]-p[j0])*(1-distance[j0][i]) for i in prior[1:]]
    def pick(key):
        a=max(red,key=key)
        other=[j for j in eligible if j!=a]
        if not other:return [a]
        # Avoid spending both slots on identical pilot responses if other evidence is available.
        b=max(other,key=lambda j: (sum(states[h][a]!=states[h][j] and '?' not in (states[h][a],states[h][j]) for h in hs),key(j)))
        return [a,b]
    def directed(j):
        return (round(sum(contrast(j)),9),split[j],-j)
    order=sorted(eligible,key=lambda j:sha(k+s+str(j)))
    first=red[0]
    other=[j for j in eligible if j!=first]
    sets=dict(guide=pick(directed),split=pick(lambda j:(split[j],-j)),
              first=[first]+other[:1],all=eligible,
              random=order[:2],disperse=[first]+([min(other,key=lambda j:sim(token(cases[first]),token(cases[j])))] if other else []))
    return dict(rank=prior,zero=0,proxy=best,short=min(prior,key=lambda i:len(feats[ids[i]])),sets=sets)
def decisions(plan,obs):
    rank=plan['rank'];old=rank[0]
    result={'first_sample':0,'medoid':old,'short':plan['short'],'proxy':plan['proxy']}
    for name,js in plan['sets'].items():
        def observations(i):return [obs[i][j] for j in js]
        def signs(i):return ''.join(e[0] for e in observations(i))
        groups=Counter(tuple(e[1] for e in observations(i)) for i in rank)
        # pass-count and vote break ties by the same static order.
        result['count_'+name]=max(rank,key=lambda i:signs(i).count('P'))
        result['vote_'+name]=max(rank,key=lambda i:groups[tuple(e[1] for e in observations(i))])
        result['loose_'+name]=max(rank,key=lambda i:signs(i).count('P')-signs(i).count('F'))
        # Both sides must be judgeable. A missing execution alone never causes a switch.
        options=[i for i in rank if js and signs(i)=='P'*len(js) and any(
            a[0]=='F' and b[0]=='P' and a[1]!=b[1] for a,b in zip(observations(old),observations(i)))]
        result[name]=options[0] if options else old
        traced=[i for i in options if any(a[0]=='F' and b[2] for a,b in zip(observations(old),observations(i)))]
        result['trace_'+name]=traced[0] if traced else old
    return result
