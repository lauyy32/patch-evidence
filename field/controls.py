"""Additional adaptive controls fixed after preflight but before any acceptance."""
from live import *
def extra(r):
    def strategy(duplicate):
        keys=set()
        asked=[]
        for j,z in enumerate(r['slots']):
            key=z['key']
            if not key:continue
            if not duplicate or key in keys:
                asked.append(j)
                if grade(r['checks'][key])==1:return j,j+1,asked
            keys.add(key)
        j,k,qs=r['plans']['k8']
        return j,k,list(dict.fromkeys(asked+list(qs)))
    return dict(first_green=strategy(False),duplicate_green=strategy(True))
if __name__=='__main__':
    rows0=rows('lock.jsonl')
    assert [r['id'] for r in rows0]==load('eligible.json')
    save('extras.json',{r['id']:extra(r) for r in rows0})
