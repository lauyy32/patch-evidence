"""Within-task edit evidence. Takes only candidate patches. No test execution."""
from collections import Counter
import re

TEST = re.compile(r"(^|/)(__tests__|tests?|specs?|testdata|testing)(/|$)|(^|/)(test_|Test[A-Z])|(_test|\.test|\.spec|Tests?)\.\w+$", re.I)
SRC = ('.py', '.pyi', '.pyx', '.rs', '.go', '.ts', '.tsx', '.js', '.jsx', '.mjs', '.java', '.kt', '.c', '.cpp', '.h', '.vue')
TOK = re.compile(r"[\w.]+|==|!=|>=|<=|<|>")
def parse(diff):
    files, deleted, added, loc, words = set(), set(), set(), set(), set()
    path, active, test = '', False, False
    plus = minus = tests = other = hunks = 0
    for line in diff.splitlines():
        if line.startswith('diff --git '):
            path, active = '', False
        if line.startswith('--- a/') and not active:
            path = line[6:].split('\t')[0]
        elif line.startswith('+++ b/') and not active:
            path = line[6:].split('\t')[0]
        elif line.startswith('@@ '):
            active = True
            test = bool(TEST.search(path))
            source = not test and path.endswith(SRC)
            if source:
                files.add(path)
                loc.add((path, line.split(' ')[1].split(',')[0]))
                hunks += 1
        elif active and line.startswith(('+','-')):
            if test:
                tests += 1
                continue
            if not source:
                other += 1
                continue
            plus += line[0] == '+'
            minus += line[0] == '-'
            if line[1:].lstrip().startswith(('#','//')):
                continue
            w = TOK.findall(line[1:])[:100]
            dst = added if line[0]=='+' else deleted
            for a in w:
                dst.add((path,a))
                words.add((path,line[0],a))
            words.update((path,line[0],a,b) for a,b in zip(w,w[1:]))
    return dict(files=files, loc=loc, old=deleted, new=added, edit=words|loc), dict(
        files=len(files), plus=plus, minus=minus, tests=tests, other=other, hunks=hunks,
        size=len(words), deleted=len(deleted), added=len(added), distinct=len(added-deleted))

def jaccard(a,b):
    n = len(a & b)
    return n/max(1,len(a)+len(b)-n)

def comparison(x, peers, prefix):
    """Disentangle peer-supported edits left out from additions peers did not make."""
    out = {}
    for part, values in x.items():
        rows = [p[part] for p in peers]
        sims = [jaccard(values,y) for y in rows]
        key = prefix + part
        out['sim_'+key] = sum(sims)/max(1,len(sims))
        out['near_'+key] = max(sims,default=0)
        counts = Counter(a for y in rows for a in y)
        common = {a for a,n in counts.items() if 2*n>len(rows)}
        missing = common-values
        out['miss_'+key] = len(missing)
        out['hit_'+key] = len(common & values)/max(1,len(common))
        out['unique_'+key] = len(values-counts.keys())/max(1,len(values))
        out['omit_'+key] = sum(n*n for a,n in counts.items() if a not in values)/max(1,sum(n*n for n in counts.values()))
    return out
