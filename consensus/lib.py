from pathlib import Path
from collections import Counter,defaultdict
import hashlib, json, subprocess as sp, csv, sys, io, tarfile
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def txt(v):return json.dumps(v,sort_keys=True,ensure_ascii=True,separators=(',',':'),allow_nan=False)
def save(p,x):Path(p).write_bytes((txt(x)+'\n').encode())
def read(p):return json.loads(Path(p).read_bytes())
def write(p,rs):
 with open(p,'w',encoding='utf8',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rs[0]),lineterminator='\n');w.writeheader();w.writerows(rs)
def rows(p):
 with open(p,encoding='utf8') as f:return list(csv.DictReader(f))
def mark(s,paths):
 p=Path(s+'.lock');assert not p.exists()
 save(p,{Path(k).as_posix():sha(k) for k in paths});print(p,sha(p))
def check(s):
 for k,h in read(s+'.lock').items():assert sha(k)==h,k
refs={
'markdown':['commonmark','markdown-it','micromark','marked'],
'grapheme':['unicode-segmenter','graphemer','graphemesplit','grapheme-splitter','Intl'],
'toml':['@iarna/toml','@ltd/j-toml','smol-toml','toml','js-toml'],
'uri':['uritemplate','url-template','uri-templates','uri-template','uri-template-lite'],
'week':['luxon','date-fns','moment','dayjs','@js-joda/core'],
'semver':['semver','semver-parser','compare-versions','semver-compare-lite']}
node='node@sha256:83d923b3c7447fd998cbada9d918d67f64efc7375a104f4ce681f0e8cd496400'
def isolated(image,files,cmd,log):
 buf=io.BytesIO()
 with tarfile.open(fileobj=buf,mode='w') as t:
  for k,v in files.items():
   if isinstance(v,Path):t.add(v,arcname=k,filter=lambda e:e if e.isfile() or e.isdir() else None)
   else:
    h=tarfile.TarInfo(k);h.size=len(v);t.addfile(h,io.BytesIO(v))
 args=['docker','run','--rm','--network','none','--read-only','--cap-drop','ALL','--security-opt','no-new-privileges','--user','65534:65534','--memory','1300m','--cpus','2','--pids-limit','90','--tmpfs','/tmp:rw,nosuid,nodev,size=400m','-i','--entrypoint','sh',image,'-c','set -e; cd /tmp; tar xf -; '+cmd]
 with open(log,'wb') as err:return sp.run(args,input=buf.getvalue(),stderr=err,stdout=sp.PIPE,timeout=240,check=True).stdout.decode()
