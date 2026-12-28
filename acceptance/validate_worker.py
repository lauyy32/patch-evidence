import sys,json,sympy
from sympy import lambdify,symbols
from shape import value,observe
assert '/worktree/' in sympy.__file__
def check(which):
 try:
  if which=='later':
   # Reexpress sympy/sympy#26125 on the old public API.
   x=symbols('a')
   return lambdify(x,((),(x,)))(1)==((),(1,))
  if which=='issue':return lambdify([],(1,))()==(1,)
  if which=='prior':
   x,y=symbols('x y')
   return lambdify([x,y],(y,x),'sympy')(2,3)==(3,2)
  if which=='empty':return lambdify([],())()==()
 except Exception as e:return type(e).__name__
def probe(q):
 try:return ['ok',observe(lambdify([],value(q))())]
 except Exception as e:return ['exception',type(e).__name__]
cases=[c[0] for c in json.load(open('cases.json')) if c[1]=='default']
work=list(range(len(cases)))+['prior','issue','empty','later']
print(json.dumps([{str(k):probe(cases[k]) if type(k)==int else check(k) for k in work[::int(sys.argv[1])]}]))
