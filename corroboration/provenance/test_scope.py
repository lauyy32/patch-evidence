"""Expand R26 only when a hunk's scope is recoverable. Two nested sensitivities."""
import ast, json, re, textwrap
from collections import defaultdict
from pathlib import PurePosixPath
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'transfer'))
from functions import touched, retain, sha


def parse(source):
    try:
        return ast.parse(textwrap.dedent('\n'.join(source))).body
    except (SyntaxError,ValueError):
        return []


def imports(nodes):
    names=set()
    for n in nodes:
        if not isinstance(n,(ast.Import,ast.ImportFrom)):return None
        if isinstance(n,ast.ImportFrom) and n.module=="__future__":return None
        for a in n.names:
            if a.name=='*':return None
            names.add((getattr(n,"module",None),getattr(n,"level",None),a.name,a.asname))
    return names


def added(nodes):
    """New test definitions only. Never treat a shared helper as a new test."""
    result=set()
    for n in nodes:
        if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)) and n.name.startswith("test"):
            if any(re.search(r'\bfixture\b',ast.dump(x)) for x in n.decorator_list):return None
            result.add(n.name)
        elif isinstance(n,ast.ClassDef) and (n.name.startswith("Test") or n.name.endswith(("Test","Tests","TestCase"))):
            if not any(isinstance(a,(ast.FunctionDef,ast.AsyncFunctionDef)) and a.name.startswith("test") for a in n.body):
                return None
            result.add(n.name)
        else:return None
    return result or None


def clear_runs(hunk,allow_import):
    """Handle inserted definitions, and optionally non-destructive import additions."""
    head,*lines=hunk.splitlines()
    i=0
    changed=set()
    keep=[]
    reasons=set()
    while i<len(lines):
        if not lines[i].startswith(('+','-')):
            keep.append(lines[i])
            i+=1
            continue
        j=i+1
        while j<len(lines) and lines[j].startswith(('+','-')):j+=1
        run=lines[i:j]
        old=[s[1:] for s in run if s[0]=='-' and s[1:].strip() and not s[1:].lstrip().startswith('#')]
        new=[s[1:] for s in run if s[0]=='+']
        nodes=parse(new)
        names=added(nodes) if not old else None
        if names:
            changed.update(names)
            reasons.add('class' if any(isinstance(x,ast.ClassDef) for x in nodes) else 'definition')
        elif allow_import and new and all(not s.strip() or not s[0].isspace() for s in old+new):
            before,after=imports(parse(old)),imports(nodes)
            if after and before is not None and (before or not old) and before<=after:
                reasons.add('import')
            else:keep.extend(run)
        else:keep.extend(run)
        i=j
    return head,keep,changed,reasons


def attribute(hunk,allow_import):
    if not hunk:return None,{'ambiguous'}
    names=touched(hunk)
    if names is not None:return names,set()
    head,lines,names,reasons=clear_runs(hunk,allow_import)
    # Attribute changed decorator lines only when a complete decorator list
    # immediately precedes a visible test name in the same side of the diff.
    covered=set()
    for tag in ['+','-']:
        side=[(i,s[1:]) for i,s in enumerate(lines) if s and s[0] in (' ',tag)]
        for j,(_,s) in enumerate(side):
            match=re.match(r'^(\s*)(?:async\s+)?def\s+(test\w*)\b',s)
            if not match:continue
            for k in range(j-1,-1,-1):
                if not side[k][1].startswith(match[1]+'@'):continue
                block=side[k:j]
                affected=[i for i,_ in block if lines[i][0]==tag]
                if not affected:continue
                tree=parse([v for _,v in block]+[match[1]+'def test_stub(): pass'])
                if len(tree)==1 and added(tree)=={'test_stub'} and tree[0].decorator_list:
                    names.add(match[2])
                    covered.update(affected)
                    reasons.add('decorator')
    rest='\n'.join([head]+[s for i,s in enumerate(lines) if i not in covered])
    extra=touched(rest)
    if extra is None:
        # Some hunks retain the class name but omit the enclosing method.
        # Discard every sibling in the class instead of naming a method.
        scope=head.split('@@')[-1].strip()
        cls=re.match(r'class\s+([A-Za-z_]\w*)\s*[:(]',scope)
        content=[s[1:] for s in lines if s and s[0] in ' +-' and s[1:].strip()]
        if cls and content and all(s[0].isspace() for s in content):
            names.add(cls[1])
            reasons.add('class_scope')
            return names,reasons
        if allow_import and re.match(r'from\s+[\w.]+\s+import\s*\($',scope):
            # A truncated parenthesized import list, insertion only.
            edits=[s for s in lines if s and s[0] in '+-' and s[1:].strip()]
            if edits and all(re.fullmatch(r'\+\s+[A-Za-z_]\w*(?:\s+as\s+\w+)?\s*,\s*',s) for s in edits):
                before=lines[:lines.index(edits[-1])]
                if not any(')' in s for s in before):
                    return names,reasons|{'import'}
        return None,{'ambiguous'}
    return names|extra,reasons


def projection(instance):
    tests=instance.get('PASS_TO_PASS') or []
    if isinstance(tests,str):
        try:tests=json.loads(tests)
        except ValueError:tests=[]
    ids={sha(t)[:20]:t.split('[',1)[0].split('::')
         for t in tests if isinstance(t,str) and '::' in t}
    original=set(retain({'instance':instance}))
    patch=instance.get('test_patch') or ''
    paths=defaultdict(list)
    shared=[]
    for part in re.split(r'(?m)^diff --git ',patch):
        for path in set(re.findall(r'^(?:--- a/|\+\+\+ b/)([^\t\n]+)',part,re.M)):
            if PurePosixPath(path).name=='conftest.py':
                # Changed hooks/plugins can affect collection outside this subtree.
                if re.search(r'\bpytest_\w+',part):
                    shared.append(PurePosixPath('.'))
                shared.append(PurePosixPath(path).parent)
            paths[path].extend(re.split(r'(?m)(?=^@@ -)',part)[1:] or [''])
    modes=[original]
    tags=set()
    for allow in [False,True]:
        accepted=modes[-1].copy()
        for path in {p[0] for p in ids.values()}:
            if any(root in PurePosixPath(path).parents for root in shared):
                tags.add('conftest_block')
                continue
            local={'subtree'} if shared else set()
            exclude=set()
            if path in paths and (not paths[path] or not path.endswith('.py')):
                tags.add('ambiguous')
                continue
            for h in paths.get(path,[]):
                names,why=attribute(h,allow)
                if 'class_scope' in why:
                    cls=re.match(r'class\s+(\w+)',h.splitlines()[0].split('@@')[-1].strip())[1]
                    if not any(p[0]==path and cls in p[1:-1] for p in ids.values()):
                        names=None
                if names is None:
                    tags.add('ambiguous')
                    break
                exclude.update(names)
                local.update(why)
            else:
                eligible={k for k,p in ids.items() if p[0]==path and not exclude.intersection(p[1:])}
                if eligible-accepted:tags.update(local)
                if not eligible:tags.add("touched")
                accepted.update(eligible)
        modes.append(accepted)
    return modes,tags
