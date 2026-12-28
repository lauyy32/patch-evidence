"""Same learners and task weights for every information set. Blind path never opens test labels."""
import os,sys
for k in ('OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS'):os.environ[k]='1'
sys.path.insert(0,'deps')
from observe import *
from contrast import GROUPS
import numpy as np
from sklearn.ensemble import ExtraTreesClassifier,HistGradientBoostingClassifier
from sklearn.model_selection import GroupKFold
arms=dict(surface=[0],peer=[0,1],select=[0,1,3],loose=[0,1,4],gold=[0,1,2],joint=[0,1,2,3],spec=[0,1,2,5],allinfo=[0,1,2,3,5])
arms.update(freq=[0,1,2,8],context=[0,1,2,6],full=[0,1,2,3,6],rich=[0,1,2,3,5,6])
arms.update(blind=[0,1,3,7],vote=[0,1,9],transfer=[0,1,7])
def matrix(group):
 rows=[];X=[];y=[]
 for r in cohort(group):
  k=r['key'];p=P(group)
  if group=='dev':labels=load(p/'labels'/k)
  for u,(f,v,n,sim,binding) in load(p/'observed'/k).items():
   if group=='dev':
    if len(set(labels[u]))!=1:continue
    y.append(labels[u][0])
   rows.append([k,u,n,len(v),sim,f[0][-7],f[5][1],binding.count('pass'),binding.count('fail')])
   # Remove all statement stratification from the contrast, retain role, scope, signs and votes.
   for block in (6,7):
    f.append([v for j,v in enumerate(f[block]) if GROUPS[j//8] in
       ('both','single','peer','bothname','bothuse','singlename','singleuse','peername','peeruse',
        'both+','both-','single+','single-','peer+','peer-','core','conflict')])
   X.append(f)
 return rows,[np.array(xx,dtype=np.float32) for xx in zip(*X)],np.array(y)
def run(group):
 rows,X,y=matrix('dev')
 gr=np.array([r['key'] for r in cohort('dev')])
 repo={r['key']:r['repo'] for r in cohort('dev')}
 g=np.array([repo[r[0]] for r in rows]);t=np.array([r[0] for r in rows])
 counts=__import__('collections').Counter(t);w=np.array([1/counts[q] for q in t]);w/=w.mean()
 if group=='dev':
  split=list(GroupKFold(n_splits=4).split(t,y,g));xx=X
 else:
  rows,xx,_=matrix('test')
  split=[(np.arange(len(y)),np.arange(len(rows)))]
 out={}
 for name,cols in arms.items():
  if group=='dev' and len(sys.argv)>2 and name not in sys.argv[2:]:continue
  x=np.concatenate([X[i] for i in cols],axis=1);b=np.concatenate([xx[i] for i in cols],axis=1)
  prob=np.zeros(len(rows))
  for train,pred in split:
   for m in [ExtraTreesClassifier(n_estimators=96,min_samples_leaf=12,max_features=.65,random_state=18,n_jobs=4),
             HistGradientBoostingClassifier(max_iter=80,max_leaf_nodes=11,min_samples_leaf=35,l2_regularization=3,learning_rate=.07,early_stopping=False,random_state=18)]:
    m.fit(x[train],y[train],sample_weight=w[train])
    prob[pred]+=m.predict_proba(b[pred])[:,1]/2
  out[name]=prob
  if group=='dev':
   from sklearn.metrics import roc_auc_score
   print(name,round(np.average((prob>=.5)==y,weights=w),4),round(roc_auc_score(y,prob),4),flush=True)
 # At zero applicable obligations use the exact same comparator prediction.
 for a,b in [('select','peer'),('joint','gold'),('allinfo','spec'),('blind','vote'),('full','freq')]:
  if a not in out or b not in out:continue
  mask=np.array([r[2]==0 for r in rows])
  out[a][mask]=out[b][mask]
 with open(group+('_more' if group=='dev' and len(sys.argv)>2 else '_pred')+'.csv','w',newline='') as f:
  writer=csv.writer(f);writer.writerow(['key','uid','applicable','missing','clone','sites','explicitMiss','bound','incompatible',*out])
  for i,row in enumerate(rows):writer.writerow(row+[round(out[a][i],6) for a in out])
if __name__=='__main__':run(sys.argv[1])
