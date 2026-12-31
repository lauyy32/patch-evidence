"""Compare the two physical runs, separating controls from candidate submissions."""
from online import order_panels,read,D,json
from rank26 import write

def compare():
    a={v['task']:v for v in json.loads((D/'live.json').read_bytes())}
    trial=json.loads((D/'online.json').read_bytes())
    b={v['task']:v for v in trial['runs']}
    assert set(a)==set(b)
    labs=read('labels')
    rows=[]
    for task,p in order_panels():
        if task not in a:continue
        def winner(observed):
            def tier(s):
                if 'F' in s:return -1
                if s and set(s)=={'P'}:return 2
                return int('P' in s)
            return max([q for q in p if q['h'] in observed],key=lambda q:tier(observed[q['h']]))
        full=a[task]['observations']; lazy=b[task]['observations']
        u=winner(full);v=winner(lazy)
        assert set(lazy)<=set(full)
        rows.append(dict(task=task,full=len(full)-1,online=len(lazy)-1,full_sec=a[task]['sec'],online_sec=b[task]['sec'],
                    changed_checks=sum(full[h]!=lazy[h] for h in lazy),flip=int(u['h']!=v['h']),
                    full_pass=int(labs[u['t']]),online_pass=int(labs[v['t']])))
    write(D/'runtime.csv',rows)
    print({k:round(sum(x[k] for x in rows),5) for k in rows[0] if k!='task'},trial['wall'])

if __name__=='__main__':compare()
