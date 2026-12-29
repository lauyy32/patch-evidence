"""Keep the post-hoc thinning decisions in the same order as the public predictions."""
import grade,csv,gzip,base64
from pathlib import Path as P
arms=['peer','select','gold','joint']
def bundle():
 rows=grade.read('thin_pred.csv')
 with gzip.open('predictions.csv.gz','rt',encoding='utf8') as f:base=list(csv.DictReader(f))
 assert len(rows)==len(base) and all((r['key'],r['uid'])==(b['key'],b['uid']) for r,b in zip(rows,base))
 a=bytes(sum(int(float(r[k])>=.5)<<j for j,k in enumerate(arms)) + 16*int(int(r['applicable'])>0) for r in rows)
 P('thin.b64').write_bytes(base64.encodebytes(a))
def rebuild():
 a=base64.decodebytes(P('thin.b64').read_bytes())
 with gzip.open('predictions.csv.gz','rt',encoding='utf8') as f:base=list(csv.DictReader(f))
 assert len(a)==len(base) and max(a)<32
 rows=[dict(key=b['key'],uid=b['uid'],applicable=int(bool(z&16)),clone='',**{k:(z>>j)&1 for j,k in enumerate(arms)}) for z,b in zip(a,base)]
 grade.write('thin_pred.csv',rows)
if __name__=='__main__':bundle()
