from run import *
def close(a,b):
 if a==b:return True
 if not a or not b or a[0]!='F' or b[0]!='F':return False
 return math.isclose(float(a[1:]),float(b[1:]),rel_tol=1e-8,abs_tol=1e-9)
def finite(v):
 return v and v[0] in ('I','F') and math.isfinite(float(v[1:]))
def corpus(mode):
 # Index twice-executed observations. Missing, unstable, or infrastructure failures never vote.
 tmp={};stable={};counts=collections.Counter()
 for t,a,u,m,r,sites,flags,status,vals in traces(mode):
  counts['all']+=1
  k=(t,a,u,m)
  if r==0:tmp[k]=(sites,flags,status,vals);continue
  if k not in tmp:continue
  old=tmp.pop(k)
  if old!=(sites,flags,status,vals):counts['unstable']+=1;continue
  if status!='ok' and (not status.startswith('ex') or not status[2:].startswith(('java.lang.','java.io.','java.util.','org.apache.commons.','com.google.gson.','org.jsoup.','com.fasterxml.jackson.'))):counts['error']+=1;continue
  stable.setdefault(t,{}).setdefault(a,{})[u,m]=(status,vals,flags[1]=='1',sites)
  counts['paired']+=1
 save(O/(mode+'-qc.json'),counts)
 return stable
def gap(f,x):
 if not f or not x or f[0]!='ok':return []
 if x[0]!='ok':return ['!'+x[0]]
 return sorted(k for k in f[1].keys() & x[1].keys() if not close(f[1][k],x[1][k]))
def weak(f,x):
 if not f or not x or x[0]!='ok':return []
 return sorted(k for k,v in f[1].items() if v!=x[1].get(k) and close(v,x[1].get(k)))
def linear(base,val,m):
 return finite(base) and finite(val) and abs(float(base[1:]))>1e-8 and math.isclose(float(val[1:]),(2**m)*float(base[1:]),rel_tol=1e-8,abs_tol=1e-9)
def field(d,u,m,k):
 v=d.get((u,m))
 return v[1].get(k) if v and v[0]=='ok' else None
def fit(d,u,k):
 b=field(d,u,0,k)
 return all(linear(b,field(d,u,i,k),i) for i in (1,2,3))
def develop():
 rows0=[];hits=[];den=0
 for t,g in corpus('dev').items():
  f=g['fix']
  for a,x in sorted(g.items()):
   if a in ('fix','bug'):continue
   for (u,m),v in sorted(x.items()):
    if m or v[0]!='ok' or (u,m) not in f:continue
    den+=1
    for k in weak(f[u,m],v):
     if not fit(x,u,k):continue
     for i in range(10):
      y=field(x,u,i,k);b=field(f,u,i,k)
      if not finite(y) or not finite(b):break
      pred=float(v[1][k][1:])*2**i
      witness=i>=4 and not linear(v[1][k],y,i) and linear(v[1][k],b,i)
      row=dict(task=t,arm=a,seed=u,sites=v[3],observer=k,multiplier=2**i,response=y[1:],prediction=pred,reference=b[1:],confirmed=int(witness))
      rows0.append(row)
      if witness:hits.append(row);break
 write(O/'development.csv',rows0)
 print(den,len(rows0),len(hits),collections.Counter((r['seed'],r['observer'],r['multiplier']) for r in hits))
if __name__=='__main__':develop()
