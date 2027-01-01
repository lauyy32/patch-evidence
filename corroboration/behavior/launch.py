"""Only ordinary tasks. Never extract or run candidate source on the host."""
import ast, concurrent.futures as cf, json, subprocess, sys, time
from pathlib import Path
from types import FunctionType

D = Path(__file__).resolve().parent
sys.path.insert(1, str(D.parents[1] / 'transfer'))
import live

IMAGE = 'sha256:56ac326bcb8ee3c959332f933347b3351b9e4d20e73900e63ef3e31c29f9e225'

def fresh(t):
    sizes, src = [], ['CASES=[]', 'registry={}']
    for i, arm in enumerate(('blind','directed')):
        p = live.W / arm / (t+'.py')
        if not p.is_file():
            sizes.append(0)
            continue
        code = p.read_text(encoding='utf8')
        anchor = json.loads((live.W/'extension.lock').read_bytes())
        assert live.digest(p.read_bytes().decode()) == anchor[arm+'/'+p.name]
        cases = ast.literal_eval(next(a.value for a in ast.parse(code).body if isinstance(a,ast.Assign) and a.targets[0].id == 'CASES'))
        sizes.append(len(cases))
        if cases:
            src += ["ns={'__name__':'card','__file__':'<card>'}",
                    f"exec(compile({code!r},'<card>','exec'),ns)",
                    f"registry[{i}]=ns['probe']",
                    f"CASES.extend(({i},q) for q in ns['CASES'])"]
    src += ['def probe(case):','    return registry[case[0]](case[1])']
    return ('\n'.join(src)+'\n' if sum(sizes) else '', *sizes)

def execute(local, cache):
    cache.mkdir(exist_ok=True, parents=True)
    jobs = [j for j in live.panels() if fresh(j[0])[0]]
    image = subprocess.check_output(['docker','image','inspect','patch-evidence19:final','--format','{{.Id}}']).decode().strip()
    assert image == IMAGE
    # Inherit the exact network isolation, bind mounts, limits, no-pull and worker.
    run = FunctionType(live.launch.__code__,dict(vars(live),amplify=fresh),argdefs=(None,))
    start = time.perf_counter()
    with cf.ThreadPoolExecutor(4) as ex:
        batch = [ex.submit(run,j,local,cache) for j in jobs]
        for f in batch:f.result()
    elapsed = time.perf_counter()-start
    results=[json.loads((cache/(t+'.json')).read_bytes()) for t,_ in jobs]
    out = cache/'supplement.json'
    with out.open('x',encoding='utf8') as f:
        json.dump(dict(wall=elapsed,runs=results,image=image), f, sort_keys=True)
    print('tasks', len(jobs), 'wall',elapsed)
if __name__=='__main__':
    execute(*map(Path,sys.argv[1:]))
