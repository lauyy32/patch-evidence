"""Cost of exact decisions on identical card availability. No time conversion."""
from common import *
from priority import choose,pooled_score
import sys,itertools
sys.path.insert(0,str(D/'behavior'))
from expanded import expanded
from intervention import add_controls,features,cohort,pools,live

def consume(order,width,query,mode,schedule):
    """Block 0: old. Block 1: paired generated cards. Block 2: direct card."""
    def count(i,blocks):return sum(query(i,j).count('P') for j in blocks if width[j])
    def first(i):return width[2] and query(i,2)=='P'*width[2]
    if mode=='priority' and width[2]:
        for i in order:
            if first(i):return i
    if mode=='lex' and width[2] and schedule[0]==2:
        passed=[i for i in order if first(i)]
        if len(passed)==1:return passed[0]
        if passed:order=passed
        mode='priority'
    value=-1
    winner=order[0]
    for i in order:
        if mode=='lex' and width[2]:
            bound=(1+sum(width[:2]))*int(first(i))
        else:bound=0
        blocks=[j for j in schedule if j!=2 or mode=='flat']
        remaining=sum(width[j] for j in blocks)
        for j in blocks:
            if bound+remaining<=value:break
            bound+=count(i,[j])
            remaining-=width[j]
        if bound>value:winner,value=i,bound
        if value==sum(width[:2])+(width[2] if mode=='flat' else
                                (1+sum(width[:2]) if mode=='lex' and width[2] else 0)):break
    return winner

def main():
    data=add_controls(expanded(),all_sources=True)['single']
    y=live.read('labels')
    rows=[]
    jobs=[(m,s) for m in ('priority','lex','flat') for s in itertools.permutations(range(3))
          if m=='flat' or s[-1]==2 or (m=='lex' and s[0]==2)]
    used=defaultdict(set)
    possible=set()
    for mode,schedule in jobs:
        for t,m,qs,g in data:
            xs=[set(features[t][q['h']]) for q in qs]
            refs=[set(features[t][v[0]['h']]) for k,v in pools[t]['target'].items() if k!=m]
            score=[round(pooled_score(x,xs[:i]+xs[i+1:])+pooled_score(x,refs),12) for i,x in enumerate(xs)]
            order=sorted(range(len(xs)),key=lambda i:-score[i])
            width=[len(g[0][0]),len(g[1][0])+len(g[2][0]),len(g[3][0])]
            possible.update((t,q['h'],j) for q in qs for j,n in enumerate(width) if n)
            cache={}
            def query(i,j):
                s=g[0][i+1] if j==0 else g[1][i+1]+g[2][i+1] if j==1 else g[3][i+1]
                assert len(s)==width[j] and s
                cache[i,j]=s
                return s
            if width[2]:assert 'F' in g[3][0] and '?' not in g[3][0]
            winner=consume(order,width,query,mode,schedule)
            cases=[''.join(s) for s in zip(*g[:-1])][1:]
            assert winner==choose(xs,refs,cases,g[3][0],g[3][1:],mode=mode)
            counts=Counter(j for i,j in cache)
            used[mode,''.join(map(str,schedule))].update((t,qs[i]['h'],j) for i,j in cache)
            rows.append(dict(mode=mode,plan=''.join(map(str,schedule)),task=t,config=m,correct=int(y[qs[winner]['t']]),
                             calls=len(cache),full=len(xs)*sum(w>0 for w in width),
                             old=counts[0],paired=counts[1],direct=counts[2]))
    groups=defaultdict(list)
    for row in rows:groups[row['mode'],row['plan']].append(row)
    save('demand.csv',[dict(mode=m,plan=s,unique=len(used[m,s]),unique_full=len(possible),**{k:sum(r[k] for r in z) for k in
                          ('correct','calls','full','old','paired','direct')}) for (m,s),z in groups.items()])
    best={m:min((sum(r['calls'] for r in z),s) for (k,s),z in groups.items() if k==m)[1] for m,s in groups}
    save('demand_rows.csv',[r for r in rows if r['plan']==best[r['mode']]])
if __name__=='__main__':main()
