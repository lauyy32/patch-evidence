"""Post-reveal sensitivity to Java's incomplete runs. Reads raw public JSON only."""
import csv
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean

def read(path):
    with open(path, encoding='utf8', newline='') as f:
        return list(csv.DictReader(f))

def rebuild():
    files = json.loads(Path('multi_sources.json').read_bytes())
    def raw(path):
        data = (Path('multi_raw') / path).read_bytes()
        header = b'blob %d\0' % len(data)
        assert hashlib.sha1(header + data).hexdigest() == files[path], path
        return json.loads(data)
    rows = {r['task']: r for r in read('multi_cohort.csv') if r['status']=='use'}
    votes = defaultdict(list)
    for path in sorted(files):
        if not path.endswith('/results.json'):
            continue
        log = raw(path)
        ok = set(log.get('success_ids', log.get('resolved_ids', [])))
        fail = set(log.get('failure_ids', log.get('unresolved_ids', [])))
        excluded = {i for field in ('error_ids','empty_patch_ids','incomplete_ids')
                    for i in log.get(field, [])}
        done = set(log.get('completed_ids', ok | fail))
        patches = raw(path.replace('/results.json','/preds.json'))
        if isinstance(patches, list):
            as_dict = {p['instance_id']: p for p in patches}
            assert len(as_dict)==len(patches)
            patches = as_dict
        removed = 0
        for task, p in patches.items():
            text = p['model_patch'] or ''
            if task not in rows or not text.strip():
                continue
            uid = hashlib.sha256(text.encode()).hexdigest()
            key = rows[task]['key'], uid
            votes[key]
            if task not in excluded and (task in ok) != (task in fail):
                votes[key].append((int(task in ok), task in done))
                removed += task not in done
        if (ok | fail) - done:
            print(path, 'pass/fail outside completed:',len(ok-done),len(fail-done),
                  'excluded in-cohort votes:',removed)
    def classify(values, strict):
        verdicts = {str(y) for y, valid in values if valid or not strict}
        if len(verdicts) == 1:
            return next(iter(verdicts))
        return 'conflict' if verdicts else 'unknown'
    return [{k:classify(v, strict) for k,v in votes.items()} for strict in (False,True)]

def main():
    for p, v in json.loads(Path('multi.lock').read_bytes()).items():
        assert hashlib.sha256(Path(p).read_bytes()).hexdigest()==v, p
    normal, strict = rebuild()
    expected = {(r['key'],r['uid']):r['answer'] for r in read('other_answers.csv')}
    assert normal == expected
    print('changes:',Counter((normal[k],strict[k]) for k in normal if normal[k]!=strict[k]))
    pred = read('other_pred.csv')
    assert len(pred)==len(normal) and {(r['key'],r['uid']) for r in pred}==set(normal)
    repo = {r['key']:r['repo'] for r in read('multi_cohort.csv')}
    out = []
    for policy, labels in [('frozen',normal), ('require_completed_if_listed',strict)]:
        count = Counter(labels.values())
        for m,b in [('select','peer'), ('joint','gold'), ('blind','vote'), ('full','freq')]:
            task = defaultdict(list)
            for r in pred:
                y = labels[r['key'],r['uid']]
                if y not in ('1','0'):
                    continue
                hits = [int((float(r[arm])>=0.5)==int(y)) for arm in (m,b)]
                task[r['key']].append(hits[0]-hits[1])
            d = Counter(v for block in task.values() for v in block)
            n = sum(d.values())
            row = dict(policy=policy,method=m,base=b,positions=len(pred),used=n,
                       passed=count['1'],failed=count['0'],conflict=count['conflict'],
                       unknown=count['unknown'],tasks=len(task),repos=len({repo[key] for key in task}),
                       win=d[1],loss=d[-1],net=d[1]-d[-1],micro=round((d[1]-d[-1])/n,7),
                       macro=round(mean(mean(block) for block in task.values()),7))
            if policy=='frozen':
                ref = next(r for r in read('other_effects.csv') if r['method']==m and r['base']==b)
                assert all(float(ref[k])==row[k] for k in ('win','loss','net','macro'))
            out.append(row)
    with open('label_audit.csv','w',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(out[0]))
        w.writeheader()
        w.writerows(out)

if __name__=='__main__':
    main()
