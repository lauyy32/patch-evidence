"""Reconstruct one production module without importing it."""
from collect import *
import ast, collections, warnings
warnings.simplefilter("ignore",SyntaxWarning)
def apply(src,patch,path):
 lines=src.split('\n');end=0;out=[];on=False;count=0;edits=0
 it=iter(patch.split('\n'))
 for s in it:
  if s.startswith('diff --git '):on=False
  if s.startswith('+++ '):on=re.sub('^b/','',s[4:].split('\t')[0].strip())==path
  if not on or not s.startswith('@@ '):continue
  match=re.match(r'@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@',s)
  if not match:raise ValueError('header')
  l,n,r,m=[int(z if z is not None else 1) for z in match.groups()]
  l-=int(n!=0)
  if not end<=l<=len(lines):raise ValueError('range')
  old=[];new=[]
  while len(old)<n or len(new)<m:
   a=next(it,'')
   if a.startswith('\\ No newline'):continue
   if not a or a[0] not in ' +-':raise ValueError('truncated')
   if a[0]!='+':old.append(a[1:].rstrip('\r'))
   if a[0]!='-':new.append(a[1:].rstrip('\r'))
   if a[0]!=' ':edits+=1
  if len(old)!=n or len(new)!=m or lines[l:l+n]!=old:raise ValueError('context')
  out+=lines[end:l]+new;end=l+n;count+=1
 if not count:raise ValueError('empty')
 return '\n'.join(out+lines[end:]),edits
def source(i,f):return (L/'base'/i/f).read_text(encoding='utf-8-sig')
def project(i,d,cnt):
 by=collections.defaultdict(dict);original={}
 for key,c in sorted(d['patches'].items()):
  f=c['file']
  if not (L/'base'/i/f).is_file():cnt['no_base_or_single']+=1;continue
  try:
   if f not in original:
    s=source(i,f);original[f]=(s,ast.dump(ast.parse(s)))
   s,old=original[f]
   p,n=apply(s,c['diff'],f);tree=ast.parse(p);sig=ast.dump(tree)
   if sig==old:cnt['no_effect']+=1;continue
   if sig in by[f]:cnt['duplicate']+=1;continue
   by[f][sig]=(key,p,n)
  except (ValueError,UnicodeError,SyntaxError,RecursionError):cnt['parse_or_context']+=1
 if not by:return None
 f=min(by,key=lambda s:(-len(by[s]),s))
 if len(by[f])<2:return None
 return f,original[f][0],list(by[f].values())
