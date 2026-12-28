"""Mine aligned container examples from pre-repair Python tests, without importing the project."""
import ast,collections,json,itertools
TYPES={ast.Tuple:'tuple',ast.List:'list'}
def shape(x):
 return [TYPES[type(x)],[shape(e) for e in x.elts]] if type(x) in TYPES else None
def examples(text):
 # Local def-use for f = factory(..., container, ...), assert f(literals) == literal.
 for fn in ast.walk(ast.parse(text)):
  if not isinstance(fn,ast.FunctionDef):continue
  seen={}
  for s in fn.body:
   if isinstance(s,ast.Assign):
    for t in s.targets:
     if isinstance(t,ast.Name):seen[t.id]=s.value
    continue
   if not isinstance(s,ast.Assert):continue
   test=s.test
   if not isinstance(test,ast.Compare) or len(test.ops)!=1 or not isinstance(test.ops[0],ast.Eq):continue
   call=test.left;rhs=test.comparators[0]
   if not isinstance(call,ast.Call) or not isinstance(call.func,ast.Name):continue
   ctor=seen.get(call.func.id)
   if not isinstance(ctor,ast.Call) or not isinstance(ctor.func,ast.Name):continue
   for i,expr in enumerate(ctor.args):
    if type(expr) not in TYPES:continue
    try:ast.literal_eval(rhs)
    except (ValueError,SyntaxError):continue
    yield dict(fn=fn.name,line=s.lineno,factory=ctor.func.id,argument=i,kind=TYPES[type(expr)],input=shape(expr),output=shape(rhs))
def infer(records):
 groups=collections.defaultdict(list)
 for r in records:groups[r['factory'],r['argument'],r['kind']].append(r)
 return [dict(factory=k[0],argument=k[1],kind=k[2],support=[r['line'] for r in g],arities=sorted({len(r['input'][1]) for r in g}))
  for k,g in groups.items() if len({r['fn'] for r in g})>=2 and all(r['input']==r['output'] for r in g)]
def probes(rules):
 # Cold-start hypothesis: each supported constructor preserves shape under deletion,
 # duplication and nesting. Only shape is inferred. Numeric values are NOT scored.
 kinds=sorted({r['kind'] for r in rules})
 for outer in kinds:
  for size in range(4):yield [outer,[None]*size]
  for inner in kinds:
   for size in range(3):yield [outer,[[inner,[None]*size]]]
def value(tree):
 if tree is None:return 1
 kind,children=tree
 return (tuple if kind=='tuple' else list)(value(x) for x in children)
def observe(x):
 if type(x) in [tuple,list]:return [type(x).__name__,[observe(y) for y in x]]
 return None
