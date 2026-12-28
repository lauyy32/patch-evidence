"""Post-reveal checks. Run from an extracted local replay archive with this file added."""
from lib import *
import urllib.parse
sys.path.insert(0,str(Path('cmspec/test').resolve()))
from normalize import normalize_html

def run():
 for s in ('pilot','stress','outcomes'):check(s)
 js=read('trialjf.json');tw=read('twins.json')
 m={(r['domain'],r['ix']):r for r in rows('matrix.csv')}
 detail=[]
 for z in rows('judgments.csv'):
  r=m[z['domain'],z['ix']]
  if float(r['floor'])<.9 or z['phase']!='B':continue
  j=int(r['judges'][0])
  if z['raw'][j]=='T':continue
  detail.append(dict(domain=z['domain'],ix=z['ix'],id=r['id'],panel=r['judges'],js=z['raw'],py=z['rawPy'],after=z['rep'][j],same=z['rawSame']))
 write('changed.csv',detail)
 out=[]
 for name in refs['markdown']:
  for off,k in enumerate('yz'):
   wrong=removed=0
   for i,q in enumerate(tw['markdown']):
    val=js[name][i+off*len(tw['markdown'])]
    expected=q[k][0]
    if normalize_html(val)==expected:continue
    wrong+=1
    removed+=normalize_html(val.replace('\r\n','\n').replace('\r','\n'))==expected
   out.append(dict(engine=name,phase='AB'[off],frozenMiss=wrong,outputEolOnly=removed,residual=wrong-removed))
 write('lineend.csv',out)
if __name__=='__main__':run()
