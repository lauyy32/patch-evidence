import numpy as np,json,sys,warnings
from sklearn.datasets import make_classification
from sklearn.linear_model import LogisticRegressionCV
warnings.simplefilter('ignore',FutureWarning)
def evaluate(seed,grid):
 X,y=make_classification(n_samples=120,n_features=10,n_informative=4,random_state=seed)
 clf=LogisticRegressionCV(Cs=[0.2],cv=3,penalty='elasticnet',l1_ratios=grid,
      scoring='neg_log_loss',refit=False,solver='saga',random_state=0,max_iter=4000,tol=1e-6)
 try:
  clf.fit(X,y)
  scores=next(iter(clf.scores_.values()))[:,0,:]
  return dict(scores=scores.tolist(),obs=np.asarray(clf.l1_ratio_).tolist())
 except Exception as e:
  return dict(error=type(e).__name__,reason=str(e)[:130])
jobs=[(0,[0.1,0.5,0.9]),(0,[0.9,0.5,0.1]),(0,np.array([0.1,0.5,0.9]))]
for i in (21,22,23,24):
 g=[0.2,0.45,0.8]
 jobs.extend([(i,g),(i,np.array(g))])
print(json.dumps([dict(seed=i,grid=list(g),array=isinstance(g,np.ndarray),**evaluate(i,g)) for i,g in jobs[::int(sys.argv[1])]],allow_nan=False))
