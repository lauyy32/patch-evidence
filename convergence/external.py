"""Audit the supplied R2E matrix. No network, execution or third-party code."""
import ast, json, sys, hashlib
from pathlib import Path
from collections import Counter
import evaluate
from evaluate import base

def choose(pool,reg,read,m,caps):
    # pool already in stable descending verifier order. A tie keeps the earlier candidate.
    hi=max(reg[i] for i in pool)
    z=[i for i in pool if reg[i]==hi]
    if len(z)==1 or m==0:return z[0]
    winner,best=None,-1
    n=[0]*m;s=[0]*m
    for i in z:
        order=sorted(range(m),key=lambda k:(s[k]/(n[k]*caps[k]) if n[k] else .5,-caps[k],k)) if caps else range(m)
        score=0
        left=sum(caps) if caps else None
        for k in order:
            if caps and score+left<=best:break
            v=read(i,k)
            if caps:
                assert 0<=v<=caps[k]
                left-=caps[k]
            score+=v;s[k]+=v;n[k]+=1
        else:
            if score>best:best,winner=score,i
    return winner

def project(file):
    assert hashlib.sha256(file.read_bytes()).hexdigest()=='c40176c41cb412ec23de54b9d13b4b2397ea83b5e4bad690d4449b901d3879ab'
    inputs=[]
    for row in json.loads(file.read_bytes()):
        gt,reg,pr,yp,mean=[ast.literal_eval(row[k]) for k in ('gt_rewards','regression_rates','predicted_rewards','avg_yes_prob','mean_predicted_rewards')]
        pool=sorted(range(len(gt)),key=lambda i:-yp[i])[:max(3,len(gt)//2)]
        m=len(pr[0])
        assert all(len(q)==m and abs(sum(q)/m-v)<1e-6 for q,v in zip(pr,mean))
        if m==1:
            assert all(q==[0] for q in pr)
            m=0
        # Replace probabilities by their stable ranking. Keep no program text.
        inputs.append([base.key(row['Unnamed: 0']),len(gt),pool,m,
                       [int(x) for x in gt],reg,pr])
    base.compact('cells.gz',inputs)

def run():
    out=[]
    for tid,n,pool,m,gt,reg,pr in base.load('cells.gz'):
        full=max(pool,key=lambda i:(reg[i],sum(pr[i])))
        rowout=dict(id=tid,runs=n,eligible=len(pool),tests=m,
                    full_queries=len(pool)*m,selected=full,passed=int(gt[full]))
        for tag,caps in [('reg_only',None),('stress70',[70]*m),
                         ('retrospective',[max(1,max(q[k] for q in pr)) for k in range(m)])]:
            calls=set()
            def read(i,k):
                assert (i,k) not in calls
                calls.add((i,k))
                return pr[i][k]
            j=choose(pool,reg,read,m,caps)
            assert j==full
            rowout[tag]=len(calls)
        out.append(rowout)
    base.write('external.csv',out)
if __name__=='__main__':
    if len(sys.argv)>1:project(Path(sys.argv[1]))
    run()
    rows=base.table('external.csv')
    assert len(rows)==500
    print({k:sum(int(x[k]) for x in rows) for k in rows[0] if k not in ('id','selected')})
