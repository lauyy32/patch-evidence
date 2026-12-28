"""Unpack the pinned corpus, separating unlabelled donors, queries and sealed results."""
import csv,json,hashlib,re,gzip,io
from pathlib import Path as P
from download import N,S
def h(s):
 return hashlib.sha256(s.encode() if isinstance(s,str) else s).hexdigest()
def dump(p,x):
 p.parent.mkdir(exist_ok=True,parents=True)
 with gzip.open(p,'wt',encoding='utf8') as f:json.dump(x,f,ensure_ascii=False,sort_keys=True)
def load(p):
 with gzip.open(p,'rt',encoding='utf8') as f:return json.load(f)
def source():
 sha=hashlib.sha256()
 buf=io.BytesIO()
 for i in range((N+S-1)//S):
  data=P('chunks','%04d'%i).read_bytes();sha.update(data)
  pieces=data.split(b'\n')
  for piece in pieces[:-1]:
   buf.write(piece)
   if buf.tell()<128*1024**2:yield json.loads(buf.getvalue())
   else:yield json.loads(buf.getvalue()[:1200].split(b'"problem_statement"')[0].rstrip(b', ')+b',"oversized":true}')
   buf=io.BytesIO()
  buf.write(pieces[-1])
 if buf.tell():yield json.loads(buf.getvalue())
 assert sha.hexdigest()=='8e9d154ad9c4cf519eb24e35bbbd31863dcb564d7462993d9bd6685136730246'
def main():
 old=set(P('prior.txt').read_text().splitlines())
 manifest=[]
 for t in source():
  repo=t['repo'].lower();name=t['instance_id'];key=h(name)[:16]
  group=['dev','test','test'][int(h(repo),16)%3]
  if repo in old:group='old'
  if repo in ('future-architect/vuls','gravitational/teleport','protonmail/webclients'):group='out'
  if 'oversized' in t:group='large'
  if re.search(r'(?i)\b(?:CVE-\d|vulnerability|exploit|XSS|SSRF|injection attack|remote code execution|path traversal|bypass authentication)\b',t.get('problem_statement','')):group='out'
  n=nd=0
  if group in ('dev','test'):
   cand={};labels={}
   for y,pool in enumerate(('incorrect_patches','correct_patches')):
    for patch in t[pool]:
     uid=h(patch)
     labels.setdefault(uid,[]).append(y);cand[uid]=patch
   n=len(cand);nd=min(32,n//3)
   keys=sorted(cand,key=lambda k:h('donor18'+name+k))
   root=P(group)
   dump(root/'queries'/key,dict(issue=t['problem_statement'],donors={k:cand[k] for k in keys[:nd]}))
   dump(root/'reference'/key,t['patch'])
   dump(root/'candidates'/key,{k:cand[k] for k in keys[nd:]})
   dump(root/'labels'/key,{k:labels[k] for k in keys[nd:]})
  manifest.append([key,group,repo,name,t['language'],t['swe_type'],t['base_commit'],n,nd])
 assert len({row[0] for row in manifest})==len(manifest)
 with open('cohort.csv','w',encoding='utf8',newline='') as f:
  w=csv.writer(f);w.writerow('key,group,repo,task,language,source,base,n,donors'.split(','));w.writerows(manifest)
if __name__=='__main__':main()
