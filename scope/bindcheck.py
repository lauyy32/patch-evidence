"""Bind concrete call shapes to changed Python signatures. Never eval source.
A failure concerns a hypothetical direct call, not reachability or the whole fix.
No resolution of runtime aliases, monkey patching or unseen overloads.
"""
import ast, re, inspect, warnings
from functools import lru_cache
from collections import defaultdict
from hashlib import sha256
P=inspect.Parameter
TEST=re.compile(r'(?:^|/)(?:tests?|test_[^/]+|[^/]+_test\.py)(?:/|$)',re.I)
SKIP=set('print dict list range len int str repr set tuple zip sum main open get post read write append split json dumps loads run test setup call patch assertEqual assertTrue'.split())
def hunks(diff,test):
    path=''; block=[]; start=0
    for s in diff.splitlines()+['diff --git ']:
        if s.startswith(('diff --git ','+++ ','@@ ')):
            if block:yield start,path,block
            block=[];start=0
            if s.startswith('diff --git '):path=''
            elif s.startswith('+++ '):
                p=s[4:].split('\t')[0].removeprefix('b/')
                path=p if p.endswith('.py') and bool(TEST.search(p))==test else ''
            elif path:
                m=re.match(r'@@ -[\d,]+ \+(\d+)',s)
                if m:start=int(m[1])
        elif start and s.startswith((' ','+')):block.append((s[0],s[1:]))
def parse(s):
    try:
        with warnings.catch_warnings():
            warnings.simplefilter('ignore')
            return ast.parse(s)
    except (SyntaxError,ValueError,RecursionError,OverflowError):return None

def calls(s,wanted,example):
    t=parse(s)
    if not t:return
    for x in ast.walk(t):
        if not isinstance(x,ast.Call) or not isinstance(x.func,(ast.Name,ast.Attribute)):continue
        f=x.func;name=f.id if isinstance(f,ast.Name) else f.attr
        if name not in wanted:continue
        if any(isinstance(a,ast.Starred) for a in x.args):continue
        keys=tuple(sorted(k.arg for k in x.keywords if k.arg))
        if len(set(keys))!=len(x.keywords):continue
        values=x.args+[k.value for k in x.keywords]
        if any(isinstance(a,ast.Constant) and a.value==Ellipsis for a in values):continue
        if example and not any(isinstance(a,(ast.Constant,ast.Dict,ast.List,ast.Tuple)) for a in values):continue
        yield name,isinstance(f,ast.Attribute),len(x.args),keys

def derive(issue,donors):
    if not any('.py' in p for p in donors) and '.py' not in issue:return []
    words=set(re.findall(r'\b[a-zA-Z_]\w{2,}\b',issue))-SKIP
    support=defaultdict(set);origins={}
    core,_,appendix=issue.partition('New interfaces introduced:')
    title,_,req=core.partition('Requirements:')
    for origin,s in [('issue',title),('requirements',req),('appendix',appendix)]:
        for line in s.replace('\\n','\n').replace('\\"','"').splitlines():
            if re.search(r'\b(?:raises?|invalid|reject|deprecated|unsupported|should not|TypeError)\b',line,re.I):continue
            for b in re.findall(r'\x60([^\x60]{1,512})\x60',line)+[line.strip().removeprefix('>>> ')]:
                for k in calls(b,words,True):origins.setdefault(k,origin)
    for d in donors:
        if len(d)>2000000:continue
        for _,_,block in hunks(d,True):
            seen_negative=False
            for i,(sign,s) in enumerate(block):
                if re.match(r'\s*(?:async\s+)?def\s+',s):seen_negative=False
                if re.search(r'\b(?:raises|assertRaises|TypeError|except)\b',s):seen_negative=True
                if seen_negative or sign!='+' or '(' not in s or len(s)>512:continue
                for j in range(i,min(i+8,len(block))):
                    expr='\n'.join(r[1] for r in block[i:j+1]).strip()
                    if len(expr)>1200:break
                    if ')' not in expr or not parse(expr):continue
                    for k in calls(expr,words,False):
                        support[k].add((sha256(d.encode()).hexdigest(),sha256(expr.encode()).hexdigest()))
                    break
    out=[]
    for k in sorted(set(origins)|set(support)):
        n=min(len(set(z)) for z in zip(*support[k])) if support[k] else 0
        if k not in origins and n<2:continue
        name,dotted,args,keys=k
        out.append(dict(name=name,dotted=dotted,nargs=args,keywords=list(keys),origin=origins.get(k,'donor'),support=n))
    return out

def signature(a):
    params=[]
    def add(item,kind,optional=False):
        params.append(P(item.arg,kind,default=None if optional else P.empty))
    pos=a.posonlyargs+a.args
    for i,v in enumerate(pos):
        add(v,P.POSITIONAL_ONLY if i<len(a.posonlyargs) else P.POSITIONAL_OR_KEYWORD,i>=len(pos)-len(a.defaults))
    if a.vararg:add(a.vararg,P.VAR_POSITIONAL)
    for v,d in zip(a.kwonlyargs,a.kw_defaults):add(v,P.KEYWORD_ONLY,d is not None)
    if a.kwarg:add(a.kwarg,P.VAR_KEYWORD)
    return inspect.Signature(params)

@lru_cache(maxsize=1)
def signatures(patch):
    result=defaultdict(list)
    if len(patch)>2000000:return result
    for start,path,block in hunks(patch,False):
        for i,(sign,s) in enumerate(block):
            m=re.match(r'^(\s*)(?:async\s+)?def\s+([A-Za-z_]\w*)\s*\(',s)
            if not m:continue
            evidence=result[m[2]]
            evidence.append(None)
            if sign!='+' or (i==0 and start!=1):continue
            previous=next((line.split('#')[0].strip() for _,line in reversed(block[:i])
                           if line.split('#')[0].strip()),None)
            if previous is None and start!=1:continue
            if previous and (previous.startswith('@') or previous.endswith(')')):continue
            for j in range(i,min(i+18,len(block))):
                if not block[j][1].split('#')[0].rstrip().endswith(':'):continue
                src='\n'.join(t[1] for t in block[i:j+1]).strip()+'\n    pass'
                t=parse(src)
                if not t or len(t.body)!=1:continue
                a=t.body[0].args
                pos=a.posonlyargs+a.args
                bound=bool(m[1])
                if bound and (not pos or pos[0].arg!='self'):break
                try:evidence[-1]=(signature(a),bound)
                except ValueError:pass
                break
    return result

def check(rule,patch):
    matches=signatures(patch).get(rule['name'],[])
    if len(matches)!=1 or matches[0] is None:return '?'
    sig,method=matches[0]
    if method and not rule['dotted']:return '?'
    try:sig.bind(*([None]*(rule['nargs']+int(method))),**dict.fromkeys(rule['keywords']))
    except TypeError:return 'fail'
    return 'pass'

if __name__=='__main__':
    diff='+++ b/lib.py\n@@ -1,1 +1,1 @@\n'
    rule,=derive('in lib.py call \x60convert(2, mode="a")\x60',[])
    assert check(rule,diff+'+def convert(n,*,mode):')=='pass'
    assert check(rule,diff+'+def convert(n):')=='fail'
    assert check(rule,diff+'+@decorator\n+def convert(n):')=='?'
    assert check(rule,diff+'+@decorator\n+# note\n+def convert(n):')=='?'
    assert check(rule,diff+'+def convert(n, m=1, **kw):')=='pass'
    assert check(rule,diff+'+def convert(n):\n+def convert(m):')=='?'
    assert derive('lib.py \x60convert(1,**kw)\x60',[])==[]
    print('OK')

