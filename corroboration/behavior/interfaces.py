"""Extend mechanism diagnosis to all original AO / R26 tier disagreements."""
from diagnose import CARDS,IMAGE,live,D,Path,sys,json,subprocess,FunctionType

ROUTER=CARDS['raullenchai__rapid-mlx-227']
NEW={
'raullenchai__rapid-mlx-228':ROUTER.replace('151667','128798').replace('151668','128799').replace(
    'words = {','words = {0:"<｜begin▁of▁sentence｜>",1:"<｜end▁of▁sentence｜>",').replace(
    '([32],','([0,32,1],').replace('([32,33],','([32,33,1],').replace(
    '([128798,32,128799,33],','([0,128798,32,128799,33,1],'),
'raullenchai__rapid-mlx-289': r'''
CASES = [('1', '2<channel|>A', 'B'), ('12', '<channel|>AB'),
         ('12<channel|><|channel>content\nAB<channel|>',),
         ('1','2<channel|><|channel>content\nA','B<channel|>')]
def probe(case):
    from vllm_mlx.reasoning.gemma4_parser import Gemma4ReasoningParser
    parser = Gemma4ReasoningParser()
    seen = left = right = ''
    for word in ('<|channel>thought\n',*case):
        msg = parser.extract_reasoning_streaming(seen,seen+word,word)
        seen += word
        if msg is not None:
            left += msg.reasoning or ''
            right += msg.content or ''
    return [left.strip(),right.strip()], ['12','AB']
''',
'marshmallow-code__marshmallow-2925_interface': '''
CASES = [('Number','num_type'), ('Mapping','mapping_type'),
         ('Integer','num_type'), ('Dict','mapping_type')]
def probe(case):
    from marshmallow import fields
    name, hook = case
    subclass = type('MyField',(getattr(fields,name),),{})
    if name in ('Number','Mapping'):
        try:
            subclass()
        except TypeError as exc:
            # The additional criterion here is that an extension author
            # can identify the missing type hook in the error message.
            return hook in str(exc), True
        return False, True
    field = subclass()
    value = 17 if name=='Integer' else {'k':17}
    return field.deserialize(value), value
''',
'pypa__build-1027': r'''
CASES = [('v2','src',False), ('v1','src',True),
         ('v2','other',True), ('v1','other',True)]
def probe(case):
    import build, json, sys
    from pathlib import Path
    from tempfile import TemporaryDirectory
    from packaging.requirements import Requirement
    rev, folder, missing = case
    url = 'https://example.invalid/synthetic.git'
    req = f'localfixture @ git+{url}@{rev}#subdirectory={folder}'
    with TemporaryDirectory() as root:
        info = Path(root,'localfixture-1.0.dist-info')
        info.mkdir()
        (info/'METADATA').write_text('Metadata-Version: 2.1\nName: localfixture\nVersion: 1.0\n\n')
        (info/'direct_url.json').write_text(json.dumps({
            'url':url,'subdirectory':'src',
            'vcs_info':{'vcs':'git','requested_revision':'v2','commit_id':'a'*40}}))
        sys.path.insert(0,root)
        try:
            found = [list(row) for row in build.check_dependency(req)]
        finally:
            sys.path.remove(root)
    return found, [[str(Requirement(req))]] if missing else []
'''
}
ALL={**CARDS,**NEW}

def selected():
    from replay import choose,build
    for row in build()['multi']:
        d=choose(row)
        if d['old_ao']!=d['ao']:yield row[0]

def execute(local,cache):
    cache.mkdir(parents=True,exist_ok=True)
    assert set(selected())==set(ALL)
    assert subprocess.check_output(['docker','image','inspect','patch-evidence19:final','--format','{{.Id}}']).decode().strip()==IMAGE
    run=FunctionType(live.launch.__code__,dict(vars(live),amplify=lambda t:(NEW[t],4,0)),argdefs=(None,))
    pools=live.read('pools')
    results=[]
    for t in NEW:
        qs=[q for v in pools[t]['target'].values() for q in v]
        run((t,qs),local,cache)
        results.append(json.loads((cache/(t+'.json')).read_bytes()))
    with (cache/'interfaces.json').open('x',encoding='utf8') as f:
        json.dump(results,f,sort_keys=True)

if __name__=='__main__':
    execute(*map(Path,sys.argv[1:]))
