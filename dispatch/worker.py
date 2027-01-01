"""Run inside the disposable Linux container only. The ranking function sees blind traces."""
import ast,copy,doctest,hashlib,itertools,sys,json,signal,math,warnings,contextlib,io
from collections import Counter
warnings.simplefilter('ignore')
def key(s):return hashlib.sha256(s.encode()).hexdigest()[:20]
def canonical(x):
    if type(x) in (list,tuple,dict,set):
        if len(x)>100:return None
        seq=sorted(x.items(),key=repr) if type(x)==dict else sorted(x,key=repr) if type(x)==set else x
        vals=[canonical(z) for z in seq]
        if any(z is None for z in vals):return None
        return type(x).__name__+repr(vals)
    if type(x) in (str,int,bool,float,type(None)) and len(repr(x))<=512:return type(x).__name__+repr(x)
def abort(*args):raise TimeoutError
signal.signal(signal.SIGALRM,abort)
allow=set('re math string itertools collections collections.abc operator functools statistics decimal fractions unicodedata textwrap bisect heapq copy typing numbers enum datetime calendar difflib'.split())
deny=set('open eval exec compile input help print vars dir globals locals getattr setattr delattr breakpoint exit quit sleep id hash'.split())
def safe(n):
    for a in ast.walk(n):
        if isinstance(a,(ast.Import,ast.ImportFrom)):
            if isinstance(a,ast.ImportFrom) and (a.module not in allow or a.level):return False
            if isinstance(a,ast.Import) and any(x.name not in allow for x in a.names):return False
        if isinstance(a,(ast.Global,ast.Nonlocal,ast.While,ast.Try,ast.TryStar,ast.With,ast.ClassDef)):return False
        if isinstance(a,(ast.Name,ast.Attribute)):
            s=getattr(a,'id',getattr(a,'attr',''))
            if s.startswith('__') or s in deny:return False
    return True
def examples(text,name):
    try:ex=doctest.DocTestParser().get_examples(text)
    except Exception:return
    for e in ex:
        try:
            call=ast.parse(e.source.strip(),mode='eval').body
            if not isinstance(call,ast.Call) or getattr(call.func,'id',getattr(call.func,'attr',None))!=name:continue
            if any(not z.arg for z in call.keywords):continue
            args=[ast.literal_eval(x) for x in call.args]
            kw={x.arg:ast.literal_eval(x.value) for x in call.keywords}
            y=canonical(ast.literal_eval(e.want.strip()))
            if args and y and canonical((args,kw)) and len(repr(args))<400:yield (args,kw),y
        except Exception:continue
def nearby(args,hidden):
    a,b=args
    for i,x in enumerate(a):
        if type(x) in (int,float):
            if abs(x)>100000:continue
            vs=[x-3,x+2,x+5,-x-2] if hidden else [x-1,x+1,0,-x]
        elif type(x) in (list,tuple,str):
            if len(x)>70:continue
            vs=[x[1:],x[:len(x)//2],x[::-1],x[:1]+x,x+x[:2]] if hidden else [x[:-1],x[:0],x+x]
            if type(x)==str:vs+=['9'+x,x+' bb',x.swapcase()] if hidden else [x+'a',' '+x]
        elif type(x)==dict:vs=[dict(x,z=2)] if hidden else [{}]
        else:continue
        for v in vs:yield (a[:i]+[v]+a[i+1:],b)
def unique(xs,seen,cap):
    out=[]
    for x in xs:
        k=canonical(x)
        if k and k not in seen:out.append(x);seen.add(k)
        if len(out)>=cap:break
    return out
def mutations(f):
    for j,v in enumerate(ast.walk(f)):
        attr='op';idx=None
        if isinstance(v,ast.Compare) and len(v.ops)==1 and type(v.ops[0]) in (ast.Lt,ast.LtE,ast.Eq,ast.NotEq,ast.Gt,ast.GtE):
            attr='ops';choices=[[t()] for t in (ast.Lt,ast.LtE,ast.Eq,ast.NotEq,ast.Gt,ast.GtE)]
        elif isinstance(v,ast.BinOp) and type(v.op) in (ast.Add,ast.Sub,ast.Mult,ast.FloorDiv,ast.Div,ast.Mod):
            choices=[t() for t in (ast.Add,ast.Sub,ast.Mult,ast.FloorDiv,ast.Div,ast.Mod)]
        elif isinstance(v,ast.Constant) and type(v.value)==int and v.value in (0,1,2,3,4,5,10):
            attr='value';choices=[0,1,2,3,4,5,10]
        else:continue
        old=getattr(v,attr)
        out=[]
        for c in choices:
            setattr(v,attr,c);out.append(ast.unparse(f))
        setattr(v,attr,old)
        yield j,out
def evaluate(src,preamble,args):
    env={}
    res=[]
    try:
        signal.setitimer(signal.ITIMER_REAL,.08)
        exec('from __future__ import annotations\n'+preamble+'\n'+src,env)
        fn=env[ast.parse(src).body[0].name]
    except BaseException:return [None]*len(args)
    finally:signal.setitimer(signal.ITIMER_REAL,0)
    for a,b in args:
        try:
            signal.setitimer(signal.ITIMER_REAL,.04)
            x=canonical(fn(*copy.deepcopy(a),**copy.deepcopy(b)))
            res.append(x)
        except BaseException:res.append(None)
        finally:signal.setitimer(signal.ITIMER_REAL,0)
    return res
def predict(cards,neighbors,expected):
    # Boolean example verdicts and unlabeled, input-aligned outputs. Keys in fixed random order.
    n=len(cards)
    weights=[n-sum(t) for t in zip(*cards)]
    def kind(x):
        if not x:return '-'
        for v in ('int','float','bool','str','list','dict','set','tuple','NoneType'):
            if x.startswith(v):return v
    types={kind(x) for x in expected}
    def features(i):
        z=neighbors[i];ok=sum(v is not None for v in z)
        typed=sum(kind(v) in types for v in z)
        freq=sum(sum(v==w for w in col) for v,col in zip(z,zip(*neighbors)) if v)
        spread=len(set(z)-{None})
        p=sum(cards[i]);d=sum(a*b for a,b in zip(weights,cards[i]))
        return dict(static=0,count=p,complete=int(p==len(expected)),diagnostic=d,
              valid=(p,ok),typed=(p,typed),consensus=(p,freq),response=(p,spread),
              boundary=(d,typed,ok,spread,freq),soft=p+.5*typed/max(1,len(z))+.25*freq/max(1,n*len(z)))
    a=list(map(features,range(n)))
    return {m:max(range(n),key=lambda j:a[j][m]) for m in a[0]}
def work(repo,path,src,grade):
    try:tree=ast.parse(src)
    except Exception:return
    pre=[]
    for n in tree.body:
        if isinstance(n,(ast.Import,ast.ImportFrom)) and safe(n):pre.append(ast.unparse(n))
        if isinstance(n,ast.Assign) and safe(n):
            try:ast.literal_eval(n.value)
            except Exception:continue
            if all(isinstance(t,ast.Name) for t in n.targets):pre.append(ast.unparse(n))
    pre='\n'.join(pre)
    for f in tree.body:
        if not isinstance(f,ast.FunctionDef) or f.name.startswith('_') or not safe(f):continue
        ex=dict((canonical(a),(a,y)) for a,y in examples(ast.get_docstring(f) or '',f.name))
        if not ex:continue
        items=list(ex.values())[:12];pub,ys=zip(*items)
        f.decorator_list=[]
        if len(f.body)>1:f.body=f.body[1:]
        ref=ast.unparse(f)
        if len(ref)>3000:continue
        ident=key(repo+'/'+path+'/'+f.name+'/'+str(f.lineno))
        seen=set(ex)
        nbr=unique(itertools.chain.from_iterable(nearby(x,False) for x in pub),seen,18)
        if not nbr:continue
        tried=0
        for site,variants in itertools.islice(mutations(f),12):
            task=key(ident+':'+str(site))
            order=sorted(set(variants),key=lambda v:key(task+v))
            assert ref in order
            answers=[evaluate(s,pre,pub) for s in order]
            cards=[[int(a==b) for a,b in zip(t,ys)] for t in answers]
            if not all(cards[order.index(ref)]):break
            if all(map(all,cards)):continue
            # A publicly failing variant seeds the defect. Others form the edit pool.
            fault=next(i for i,row in enumerate(cards) if not all(row))
            order.pop(fault);cards.pop(fault)
            if grade:
                hidden=unique(itertools.chain.from_iterable(nearby(x,True) for x in pub),seen.copy(),30)
                target=evaluate(ref,pre,hidden)
                mask=[i for i,v in enumerate(target) if v is not None]
                scores=[]
                for s in order:
                    z=evaluate(s,pre,hidden)
                    scores.append(int(all(z[i]==target[i] for i in mask)) if mask else -1)
                yield [task,[key(v) for v in order],len(hidden),len(mask),scores]
            else:
                z=[evaluate(s,pre,nbr) for s in order]
                choices=predict(cards,z,ys)
                yield [repo,ident,task,[key(v) for v in order],cards,len(nbr),choices,
                       [[key(v) if v else '' for v in row] for row in z]]
            tried+=1
            if tried==4:break
for line in sys.stdin:
    record=json.loads(line)
    with contextlib.redirect_stdout(io.StringIO()):
        rows=list(work(*record,sys.argv[1]=='grade'))
    for row in rows:print(json.dumps(row))
