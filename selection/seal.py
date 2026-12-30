"""Write-once local SHA-256 manifests for the three analysis stages."""
from prepare import ROOT, sha
import json,sys
files={
    'design':"""PLAN.md prepare.py checks.py edits.py learn.py grade.py outcomes.py seal.py
    test_checks.py test_selection.py ../witness/statistics19.py ../witness/prior.txt ../witness/cohort.json
    dev.csv.gz dev_y.csv.gz dev_sources.json dev_flow.json dev_logflow.json development.json
    test.csv.gz test_sources.json test_flow.json test_logflow.json""",
    'predictions':'design.lock predictions.csv support.json',
    'results':'predictions.lock test_y.csv.gz effects.csv by_repo.csv by_system.csv by_language.csv summary.json'
}
if __name__=='__main__':
    stage=sys.argv[1]
    if stage!='results' and (ROOT/'test_y.csv.gz').exists():
        raise RuntimeError('Outcomes present')
    with (ROOT/(stage+'.lock')).open('xb') as f:
        manifest={p:sha((ROOT/p).read_bytes()) for p in files[stage].split()}
        f.write((json.dumps(manifest,sort_keys=True,indent=2)+'\n').encode())
    print(stage,sha((ROOT/(stage+'.lock')).read_bytes()))
