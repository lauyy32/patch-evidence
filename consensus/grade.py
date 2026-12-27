from lib import *
from challenge import extra
from survey import decide
from reduce_input import decode,build
import urllib.parse
sys.path.insert(0,str(Path('cmspec/test').resolve()))
from normalize import normalize_html
def grade():
 check('pilot');check('stress')
 base=read('cases.json');tw=read('twins.json')
 assert build(base,tw)==read('encoded.json')
 data={t:[read('trial'+t+q+'.json') for q in 'fr'] for t in 'pj'}
 original=[read(k+'.json') for k in ['forward','reverse']]
 mat={(r['domain'],int(r['ix'])):r for r in rows('matrix.csv')}
 res=[];stability=Counter()
 for d,ns in refs.items():
  n=len(base[d]);m=len(tw[d]);size=n+2*m
  for k in range(size):
   if k<n:
    phase='O';i=k;x=base[d][i]['x'];valid=base[d][i]['ok']
   else:
    t=tw[d][(k-n)%m];i=t['i'];phase='A' if k<n+m else 'B'
    x,valid=(t['a'],t['y']) if phase=='A' else (t['b'],t['z'])
   ok=set(map(txt,valid));r=mat[d,i];ids=list(map(int,r['judges']))
   def fetch(typ,name,enc):
    source=data[typ];j=k+(size if enc else 0)
    if typ=='j':
     j-=n
     if j<0:source=original;j=k
    v=source[0][name][j]
    if v!=source[1][name][-j-1]:
     stability[d,typ,name,phase,enc]+=1;return None
    if enc:v=decode(d,x,v)
    if v is None:return None
    return txt(normalize_html(v) if d=='markdown' else v)
   def label(v):return '?' if v is None or v=='?' else 'T' if v in ok else 'F'
   z=dict(domain=d,ix=i,phase=phase)
   for enc,prefix in [(False,'raw'),(True,'rep')]:
    js=[fetch('j',name,enc) for name in ns]
    py=[fetch('p',name,enc) for name in extra[d]]
    panel=[js[j] for j in ids];vote=decide(panel)
    sym={}
    def token(v):
     if label(v)!='F':return label(v)
     return sym.setdefault(v,str(len(sym)))
    z[prefix]=''.join(map(token,js))
    z[prefix+'Py']=''.join(map(token,py))
    z[prefix+'Vote']=label(vote)
    z[prefix+'Same']=int(label(vote)=='F' and len(set(panel))==1)
   if phase=='O':
    assert z['raw']==r['answers'] and z['rawVote']==r['vote'] and z['rawSame']==int(r['shared'])
   res.append(z)
 write('judgments.csv',res)
 save('instability.json',[[*a,b] for a,b in stability.items()])
 print(len(res),sum(stability.values()))
if __name__=='__main__':grade()
