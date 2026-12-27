from lib import *
import subprocess as sp,concurrent.futures as cf,tarfile,io,time
base=D/'directional/d4/framework/projects'
def norm(s):
 return re.sub(r'\s+','',s)
def apply(src,d,strict=False):
 # Use all context, allow line number drift only when unique.
 s=src.splitlines(); base0=0
 chunks=list(re.finditer(r'(?m)^@@ -(\d+)(?:,\d+)? \+(\d+)(?:,\d+)? @@.*$',d))
 if not chunks:raise ValueError('format')
 for t,m in enumerate(chunks):
  lines=d[m.end():chunks[t+1].start() if t+1<len(chunks) else None].strip('\n').splitlines()
  lines=[l for l in lines if not l.startswith('\\')]
  old=[l[1:] for l in lines if not l.startswith('+')]
  loc=int(m[1])-1+base0
  valid=lambda j:0<=j<=len(s)-len(old) and all(norm(v)==norm(s[j+i]) for i,v in enumerate(old))
  if not valid(loc):
   opts=[j for j in range(len(s)) if valid(j)]
   if len(opts)!=1:raise ValueError('ambiguous')
   loc=opts[0]
  add=[];cursor=loc
  for l in lines:
   if l.startswith('+'):add.append(l[1:])
   else:
    if not l.startswith('-'):add.append(s[cursor])
    cursor+=1
  s[loc:cursor]=add;base0+=len(add)-len(old)
 return '\n'.join(s)+'\n'
def git(proj,*args):
 return sp.check_output(['git','-C',proj,*args])
image='eclipse-temurin@sha256:c4ca466f9ff25bdb4d28ff87199655c027d37b00226469e61d53f5fa11aae873'
def taradd(t,n,b):
 if isinstance(b,str):b=b.encode()
 h=tarfile.TarInfo(n);h.size=len(b);t.addfile(h,io.BytesIO(b))
def cmd(script):
 return ['docker','run','--rm','--network','none','--read-only','--cap-drop','ALL','--security-opt','no-new-privileges','--user','65534:65534','--memory','1700m','--cpus','2.5','--pids-limit','120','--tmpfs','/tmp:rw,nosuid,nodev,size=420m','-i','--entrypoint','sh',image,'-c','set -e; cd /tmp; tar xf -; '+script]
