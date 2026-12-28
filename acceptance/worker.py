import json,sys
from shape import value,observe
import sympy
assert '/worktree/' in sympy.__file__
from sympy import lambdify
def answer(tree,mode):
 try:
  expr=value(tree)
  f=lambdify([],expr,*([mode] if mode!='default' else []))
  return ['ok',observe(f())]
 except Exception as exc:return ['exception',type(exc).__name__]
tasks=json.load(open('cases.json'))
print(json.dumps([answer(*q) for q in tasks[::int(sys.argv[1])]]))
