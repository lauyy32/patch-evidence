"""How much can direction change, independent of the acceptance labels?"""
from pipeline import load,check
from random import Random
def support():
    check('pred.lock')
    choices=load('picks.json')
    plans=load('plans.json')
    d=load('cohort.json')
    repos=sorted({d[k]['repo'] for k in choices})
    selection=[];decision=[]
    for k,t in choices.items():
        for s,p in t.items():
            sets=plans[k][s]['sets']
            if set(sets['guide'])!=set(sets['split']):selection.append((k,s))
            if p['guide']!=p['split']:decision.append((k,s))
    assert set(decision)<=set(selection)
    rng=Random(1901)
    affected={d[k]['repo'] for k,s in decision}
    omitted=sum(set(repos[rng.randrange(len(repos))] for _ in repos).isdisjoint(affected)
                for _ in range(10000))
    print('set differences, pools/tasks:',len(selection),len(set(k for k,s in selection)))
    print('decision differences, pools/tasks/repos:',len(decision),len(set(k for k,s in decision)),len(affected))
    print('forced zero redraws:',omitted,'out of 10000')
    print('absolute effect ceiling, pp:',100*sum(1/len(choices[k]) for k,s in decision)/len(choices))
if __name__=='__main__':support()
