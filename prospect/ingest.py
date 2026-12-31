"""Offline feature extraction. Do not use the embedded test specification or any grader output."""
import tarfile, json, gzip, sys, hashlib, re
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from collections import Counter
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0,str(ROOT/'selection'))
from edits import parse


def sha(s):
    return hashlib.sha256(s.encode()).hexdigest()


def old_keys():
    old = set((ROOT/'witness/prior.txt').read_text().lower().splitlines())
    for k in ('paid','multi','reserve','overlap'):
        with gzip.open(ROOT/f'arbitration/{k}_pred.gz') as f:
            old.update(v['repo'].lower() for v in json.load(f).values())
    old.update(x['repo'].lower() for x in json.loads((ROOT/'witness/cohort.json').read_bytes()).values())
    return old


def arm(repo,old):
    if repo in old or repo.split('/')[-1] in {x.split('/')[-1] for x in old}:
        return 'old'
    return 'dev' if int(sha('R24/v1/'+repo)[:8],16)%5==0 else 'external'


def activity(messages):
    # Track actually recorded tool invocations, excluding assistant reasoning.
    out = Counter()
    steps = []
    cmd = ''
    for msg in messages:
        s = msg.get('content') or ''
        if msg['role']=='assistant':
            cmd = s.rsplit('<parameter=command>',1)[-1].split('</parameter>')[0] if '<parameter=command>' in s else ''
        elif msg['role']=='tool' and cmd:
            edit = bool(re.search(r'apply_patch|sed -i|write_text|write_bytes|\.write\(|patch -p|cat\s*>',cmd))
            check = bool(re.search(r'\b(pytest|unittest|test|tox|assert|cargo test|go test|npm test|rspec|mvn test|gradlew test)\b|python[3 ]+.*(test|repro|check)',cmd,re.I))
            passed = '<returncode>0</returncode>' in s
            fail = bool(re.search(r'(\b[1-9]\d* (failed|errors?)\b|Traceback \(most recent|AssertionError|FAILED \(|^FAIL\b)',s,re.M))
            green = bool(re.search(r'\b[1-9]\d* passed\b|\bPASS\b|^OK\b|test result: ok|Tests run: [1-9]',s,re.M))
            out['edit'] += edit
            out['cmd'] += 1
            out['bad'] += not passed
            if edit:steps.append('e')
            if check:
                out['suite'] += bool(re.search(r'pytest|unittest|go test|cargo test|npm test',cmd))
                out['check'] += 1
                result = 'r' if fail or not passed else 'g' if green else 'u'
                out[result]+=1
                steps.append(result)
            cmd = ''
    seq = ''.join(steps)
    tail = seq.rsplit('e',1)[-1]
    return [out[k] for k in ('cmd','edit','bad','suite','check','g','r','u')]+[
        int('r' in seq and 'g' in seq.split('r',1)[1]),tail.count('g'),tail.count('r'),
        int(tail.endswith('g')),int(tail.endswith('r')),int(bool(tail))]


def featurize(j):
    d = j.get('model_patch') or ''
    ok = bool(d.strip()) and len(d.encode())<=250000
    parts,shape = parse(d if ok else '')
    terms = set(re.findall(r'[a-zA-Z_][a-zA-Z_0-9]{2,}',j['messages'][1]['content'].split('</pr_description>')[0].lower()))
    ids = sorted({sha(str(e))[:16] for e in parts['edit']})
    up = {x.lower() for f,x in parts['new']}
    down = {x.lower() for f,x in parts['old']}
    attr = [len(d),len(ids),*shape.values(),len(up & terms),len(down & terms),len((up-down)&terms),
            len(terms),int(j['exit_status']=='Submitted'),j['n_steps'],j['all_tokens_length'],
            *activity(j['messages'])]
    return int(ok),ids,attr


def job(args):
    path,tag,idx,folder = args
    old = old_keys()
    dest = folder/f'{tag}-{idx}.gz'
    with tarfile.open(path,'r|gz') as z, gzip.open(dest,'wt',encoding='utf8') as f:
        for m in z:
            if not m.isfile() or not m.name.endswith('.json'):continue
            raw = z.extractfile(m).read()
            j = json.loads(raw.split(b',\n  "prompt_token_ids":',1)[0]+b'}') if b',\n  "prompt_token_ids":' in raw else json.loads(raw)
            k = j['instance_id']
            repo = j['instance']['repo'].lower().strip('/')
            name = m.name[:-5]
            slot = int(name.rsplit('_',1)[1])
            record = [arm(repo,old),repo,k,j['instance'].get('base_commit'),tag,sha(name),slot,*featurize(j)]
            print(json.dumps(record,separators=(',',':')),file=f)
    print(dest.name,flush=True)


def jobs(folder):
    for tag in ['iter2','combo2']:
        meta = json.loads((folder/(tag+'-rl-rollouts.json')).read_bytes())
        for s in meta['siblings']:
            if not s['rfilename'].startswith('trajectories_'):continue
            f = folder/('' if tag=='iter2' else tag)/s['rfilename']
            assert f.stat().st_size==s['size']
            yield f,tag,f.name.split('_')[1][:2],folder


if __name__=='__main__':
    with ProcessPoolExecutor(5) as pool:
        list(pool.map(job,jobs(Path(sys.argv[1]))))
