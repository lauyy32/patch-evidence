"""Exploratory alternatives on the same per-pool gradients, no cross-system votes."""
from replay import overlap,features,tier,score,build,table

def contrast(row):
 t,m,qs,groups=row
 k=len(qs)
 I=range(k)
 X=[set(features[t][q['h']]) for q in qs]
 scores=overlap(X)
 ao=scores['ao']
 K=[[len(x&z)/max(1,len(z))*(len(x&z)/max(1,len(x)))**0.3 if i!=j else 0 for j,z in enumerate(X)] for i,x in enumerate(X)]
 cols=set(tuple(c) for group in groups for c in zip(*group) if c[0]=='F' and 'P' in c[1:] and set(c[1:])!={'P'})
 flat=[''.join(col) for col in zip(*groups)][1:]
 Q=list(map(tier,flat))
 G=[sum(c[i+1]=='F' for c in set(tuple(c) for g in groups for c in zip(*g) if c[0]=='P')) for i in I]
 out={};leader=max(I,key=ao.__getitem__);out['ao']=leader
 out['ptv']=max(I,key=scores['ptv'].__getitem__)
 out['tier']=max(I,key=lambda i:(Q[i],ao[i]))
 out['count']=max(I,key=lambda i:(flat[i].count('P'),ao[i]))
 out['g1']=out['tier'] if Q.count(max(Q))>=2 else leader
 out['omit']=max(I,key=scores['omit'].__getitem__)
 for rep in [1,2]:
  valid=[c for c in cols if len({qs[i]['h'] for i in I if c[i+1]=='P'})>=rep]
  P=[sum(c[i+1]=='P' for c in valid) for i in I]
  N=[sum(c[i+1]=='F' for c in valid) for i in I]
  def avg(a):return sum(a)/max(1,len(a))
  pos=[avg([avg([K[i][j] for j in I if i!=j and c[j+1]=='P']) for c in valid if c[i+1]=='P']) for i in I]
  neg=[avg([avg([K[i][j] for j in I if c[j+1]=='F']) for c in valid if c[i+1]=='P']) for i in I]
  for names,fn in [
   ('red',lambda i:(P[i],)),
   ('reg',lambda i:(-G[i],P[i])),
   ('pos',lambda i:(P[i],pos[i])),
   ('con',lambda i:(P[i],pos[i]-neg[i])),
   ('regcon',lambda i:(-G[i],P[i],pos[i]-neg[i])),
   ('conAO',lambda i:(P[i],ao[i]+pos[i]-neg[i])),
   ('conNeg',lambda i:(P[i],ao[i]-neg[i])),
   ('omit',lambda i:(P[i],scores['omit'][i] if valid else 0)),
   ('conOmit',lambda i:(P[i],scores['omit'][i]+pos[i]-neg[i] if valid else 0)),
   ('discount',lambda i:(P[i],pos[i]*(1-neg[i]))),
   ('source',lambda i:(P[i],ao[i]*pos[i]/(neg[i]+0.0001))),
   ('conAdd',lambda i:(P[i]+pos[i]-neg[i],)),
   ('weight',lambda i:(P[i]+(pos[i]-neg[i])*len(valid),)),
   ('match',lambda i:(P[i],-N[i],pos[i]-neg[i])),
   ('conThr',lambda i:(int(P[i]>0),pos[i]-neg[i])),
  ]:
   out[names+str(rep)]=max(I,key=lambda i:(*fn(i),ao[i]))
 return out


def summary():
    rows=score(build(),contrast)
    table('contrast.csv',['method']+list(rows),[
        [n,*[sum(y[d[n]] for t,m,qs,d,y in cases) for cases in rows.values()]]
        for n in rows['multi'][0][3]])

if __name__=='__main__':summary()
