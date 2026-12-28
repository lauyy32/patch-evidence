"""Restricted contract induction from sibling array properties in a NumPy-style docstring."""
import ast,re,math,statistics
from collections import defaultdict
def recover(src):
 rules=[]
 for cls in ast.parse(src).body:
  if not isinstance(cls,ast.ClassDef):continue
  doc=ast.get_docstring(cls) or ''
  groups=defaultdict(list)
  for m in re.finditer(r'(?m)^(\w+_) : array[^\n]*\n((?:[ \t]+[^\n]*\n)+)',doc):
   prop=m[1];var=prop[:-1]
   body=' '.join(m[2].replace(chr(96),'').split())
   normalized=re.sub(r'\b'+re.escape(var)+r'\b','{arg}',body)
   pattern=r"If (\w+) is set to (False|True), then for each class, the best \{arg\} is the average of the \{arg\}(?:'s|s) that correspond to the best scores for each fold\."
   cond=re.search(pattern,normalized)
   if cond and re.search(r'(?m)^'+cond[1]+r' : bool',doc):
    groups[cond[0]].append(dict(cls=cls.name,prop=prop,guard=cond[1],value=cond[2]=='True',reduce='mean',select='fold_argmax'))
  for group in groups.values():
   if len(group)>1:rules.extend(group)
 return rules
def apply(rule,guard,grid,scores,reported):
 if guard.get(rule['guard'])!=rule['value']:return '?'
 if any(len(s)!=len(grid) or not all(map(math.isfinite,s)) or s.count(max(s))!=1 for s in scores):return '?'
 if not scores:return '?'
 wanted=statistics.mean(grid[s.index(max(s))] for s in scores)
 if not reported:return False
 return all(x is not None and math.isclose(x,wanted,rel_tol=1e-9,abs_tol=1e-10) for x in reported)
