from pathlib import Path
import sys,json,hashlib,collections,csv,re,ast,itertools,math
R=Path(__file__).resolve().parent
D=R.parent
W=R/'data';O=R/'results';A=R/'archive'
for p in W,O,A:p.mkdir(exist_ok=True)
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def save(p,t):
 p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((json.dumps(t,ensure_ascii=True,sort_keys=True,separators=(',',':'))+'\n').encode())
def sha(t):return hashlib.sha256(t.encode() if isinstance(t,str) else t).hexdigest()
def rows(p):
 with p.open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
def write(p,rs):
 if not rs:return
 with p.open('w',encoding='utf-8-sig',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rs[0]),lineterminator='\n');w.writeheader();w.writerows(rs)
