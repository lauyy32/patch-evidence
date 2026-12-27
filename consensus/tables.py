from lib import *
import itertools
from challenge import extra
def analyze(matrix,events):
 index={(r['domain'],r['ix']):r for r in matrix}
 assert len(index)==len(matrix)
 assert len({(r['domain'],r['ix'],r['phase']) for r in events})==len(events)
 assert {(r['domain'],r['ix']) for r in events if r['phase']=='O'}==set(index)
 assert {(r['domain'],r['ix']) for r in events if r['phase']=='A'}=={(r['domain'],r['ix']) for r in events if r['phase']=='B'}
 out=[];arms=[];choices=[]
 for d,names in refs.items():
  m=[r for r in matrix if r['domain']==d]
  votes=opps=anyhit=0
  for f in range(5):
   train=[r for r in m if int(r['fold'])!=f]
   scores=[sum(r['answers'][j]=='T' for r in train)/len(train) for j in range(len(names))]
   top=sorted(range(len(names)),key=lambda j:(-scores[j],names[j]))[:3]
   panels=list(itertools.combinations([i for i,s in enumerate(scores) if s>=.9],3))
   for r in m:
    if int(r['fold'])!=f:continue
    assert ''.join(map(str,top))==r['judges'] and scores[top[-1]]==float(r['floor'])
    mistakes=sum(len({r['answers'][j] for j in panel})==1 and r['answers'][panel[0]].isdigit() for panel in panels)
    votes+=len(panels);opps+=mistakes;anyhit+=mistakes>0
  choices.append(dict(domain=d,panels_x_items=votes,unanimous_errors=opps,distinct_items=anyhit))
  for th in [0.9,0]:
   for ph in 'OAB':
    sub=[r for r in events if r['domain']==d and r['phase']==ph and float(index[d,r['ix']]['floor'])>=th]
    def ids(r):return list(map(int,index[d,r['ix']]['judges']))
    def pick(r,a):return r[a][ids(r)[0]]
    same=[r for r in sub if int(r['rawSame'])]
    for r in sub:
     for a in ['raw','rep']:
      panel=[r[a][j] for j in ids(r)]
      assert (len(set(panel))==1 and panel[0].isdigit())==bool(int(r[a+'Same']))
      assert (max(Counter(v for v in panel if v.isdigit()).values(),default=0)>=2 and '?' not in panel)==(r[a+'Vote']=='F')
     if ph=='O':assert r['raw']==index[d,r['ix']]['answers']
    acc=[sum(r['raw'][ids(r)[j]]=='T' for r in sub) for j in range(3)]
    out.append(dict(domain=d,min_train=th,phase=ph,n=len(sub),hit1=acc[0],hit2=acc[1],hit3=acc[2],
     voteError=sum(r['rawVote']=='F' for r in sub),voteMissing=sum(r['rawVote']=='?' for r in sub),
     same=len(same),otherJS=sum('T' in r['raw'] for r in same),anyPy=sum('T' in r['rawPy'] for r in same),
     rep1=sum(pick(r,'rep')=='T' for r in same),repVote=sum(r['repVote']=='T' for r in same)))
    def arm(name,fn):
     v=[(fn(r,'raw'),fn(r,'rep')) for r in sub]
     hit=sum(a=='T' for a,b in v);new=sum(b=='T' for a,b in v)
     arms.append(dict(domain=d,min_train=th,phase=ph,arm=name,n=len(v),before=hit,after=new,
       corrected=sum(a not in 'T?' and b=='T' for a,b in v),filled=sum(a=='?' and b=='T' for a,b in v),
       lost=sum(a=='T' and b!='T' for a,b in v),unknown_before=sum(a=='?' for a,b in v),unknown_after=sum(b=='?' for a,b in v),net=new-hit))
    arm('top',pick);arm('vote',lambda r,a:r[a+'Vote'])
    for i,name in enumerate(extra[d]):arm('py/'+name,lambda r,a:r[a+'Py'][i])
    for i,name in enumerate(names):arm('js/'+name,lambda r,a:r[a][i])
 return {'transfer.csv':out,'effects.csv':arms,'panels.csv':choices}
if __name__=='__main__':
 for p,rs in analyze(rows('matrix.csv'),rows('judgments.csv')).items():write(p,rs)
