"""Aggregate-only bridge to the separate ICPC RENE release. No model or source execution."""
from pathlib import Path
import hashlib, io, csv, json, sys, zipfile
from collections import defaultdict

ROOT=Path(__file__).resolve().parent
def read(path):
    raw=Path(path).read_bytes()
    assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()=='410c36f76e6cd02a70285d9746bac5d49d184b6a'
    z=zipfile.ZipFile(io.BytesIO(raw))
    def table(name):
        return list(csv.DictReader(io.StringIO(z.read('data/'+name+'.csv').decode('utf8'))))
    c=table('versions/input-audit/canonical-82')
    same=[r for r in c if r['vuln_prompt_sha256']==r['fixed_prompt_sha256']]
    w=table('versions/input-audit/window-17')
    assert {r['case_id'] for r in w} <= {r['case_id'] for r in same}
    a=table('patches/eight-case-verdicts')
    arms=defaultdict(dict)
    for r in a:
        if r['model']=='qwen7b':arms[r['case']][r['arm']]=r['primary']
    out=dict(version_pairs=len(c),identical=len(same),
        aligned=len(w),aligned_paired_correct=sum(r['change_aligned_vuln_verdict']=='vulnerable' and
        r['change_aligned_fixed_verdict']=='benign' for r in w),qwen7b_repairs=len(arms),
        upstream_accepted=sum(m['full-real-reference']=='benign' for m in arms.values()),
        reconstructed_pair_correct=sum(m['annotated-security-complete']=='benign' and
        m['support-only-insufficient']=='vulnerable' for m in arms.values()))
    flow=table('versions/flow-ablation/four-model-results')
    out['summary_ablation']=flow
    (ROOT/'rene.json').write_bytes((json.dumps(out,indent=2)+'\n').encode())
    print(out)
if __name__=='__main__':read(sys.argv[1])
