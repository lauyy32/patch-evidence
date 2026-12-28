"""Static obligations from supplied benchmark text. Never run a patch.

The public-interface appendix can encode the developer solution. Keep its
results separate from evidence derived from the original issue. 'pass' means
a declaration witness or an explicitly requested file is present in the diff,
not that the API behaves correctly. Missing target files may be acceptable
under other designs. Ambiguous references and unparseable edits abstain.
"""
import re
from functools import lru_cache
from pathlib import PurePosixPath

PATH = r'(?:[\w.-]+/)*[\w-]+(?:\.[\w.-]+)+'
FIELD = re.compile(
    r'^[\s>*"·#-]*(?:(?:function|method|class|interface|type|variable|component|struct|constant|file) +)?'
    r'(name|function|method|class|interface|struct|path|file ?path|file|location|description|summary|purpose)'
    r'[* ]*:[* ]*(.*)$', re.I)
SUPPORTED = {'.py','.go','.ts','.tsx','.js','.jsx','.rs','.rb','.php','.java','.cs','.cpp','.c','.vue'}
DECL = (
    r'^\s*(?:(?:export|default|static|declare|public|private|abstract|protected|final|pub|async|sealed|override|readonly|new|open|extern)\s+)*'
    r'(?:(?:class|interface|type|struct|enum|trait|fn|def|function|var|const|let|module|record|func)\s+(?:\([^)]*\)\s*)?'
    r'|(?:[\w.<>,?:\[\]*]+\s+){1,3}(?=[A-Za-z_$][\w$]*\s*\()'
    r'|(?=[A-Za-z_$][\w$]*\s*\([^;{}]*\)\s*(?:\{|:))'
    r'|(?=[A-Za-z_$][\w$]*\s*=))'
)
def clean(p):
    return p and not p.startswith(('/', '.')) and '..' not in p and re.fullmatch(PATH,p)

def derive(issue):
    """Only explicit 'new' clauses. Never infer additions from an observed call."""
    pre, sep, appendix = issue.replace('\\n','\n').replace('\\"','"').partition('New interfaces introduced:')
    head, marker, req = pre.partition('Requirements:')
    out = []
    def put(origin, kind, path, name=''):
        if clean(path):
            r = dict(origin=origin,kind=kind,path=path,name=name)
            if r not in out: out.append(r)
    for origin,part in [('issue',head),('requirements',req)]:
        for s in part.splitlines():
            if re.search(r'\b(?:example|optional|could|might|not|instead|either|or|e\.g)\b',s,re.I):
                continue
            if re.search(r'\b(?:create|add|introduce)\s+(?:a |two |the )?(?:new )?files?\b|\bnew files?\b.*\b(?:should|must) be (?:created|added)\b',s,re.I):
                for path in re.findall(r'\x60('+PATH+r')\x60',s.split('with the content')[0]):
                    put(origin,'file',path)
    if not sep: return out
    names, paths = [], []
    def flush():
        if len(names)==1 and len(set(paths))==1:
            name=names[0]
            p=paths[0]
            if name==PurePosixPath(p).name:
                put('appendix','file',p)
            elif re.fullmatch(r'[A-Za-z_$][\w$]*',name) and PurePosixPath(p).suffix in SUPPORTED:
                put('appendix','binding',p,name)
        names.clear()
        paths.clear()
    for raw in appendix.splitlines():
        m=FIELD.match(raw.strip())
        if not m:continue
        key=m[1].lower()
        body=m[2].strip(' \x60*"')
        if key in ('description','summary','purpose'):
            flush()
        elif key in ('file path','filepath','file','path','location'):
            found=re.findall(r'(?<![\w./-])('+PATH+r')(?![\w/-])',body)
            if len(found)==1 and clean(found[0]):paths.append(found[0])
            else:paths.append('')
        else:
            if names:flush()
            name=body.split('(')[0].strip(' \x60*')
            names.append(name)
    flush()
    return out

@lru_cache(maxsize=1)
def changes(patch):
    files={}
    path=None
    for line in patch.splitlines():
        if line.startswith('diff --git '):
            path=None
        elif line.startswith('+++ '):
            path=line[4:].split('\t')[0].removeprefix('b/')
            files.setdefault(path,[])
        elif path and line.startswith('+'):
            files[path].append(line[1:])
    return files

def check(rule,patch):
    files=changes(patch)
    if not files or 'Binary files ' in patch or 'GIT binary patch' in patch: return '?'
    path=rule['path']
    if path not in files:
        if any(p.rsplit('/',1)[-1]==path.rsplit('/',1)[-1] for p in files): return '?'
        return 'fail'
    lines=files[path]
    if not lines:return '?'
    if rule['kind']=='file':return 'pass'
    name=re.escape(rule['name'])
    whole=r'(?<![\w$])'+name+r'(?![\w$])'
    pat=re.compile(DECL+whole)
    for line in lines:
        if re.match(r'^\s*(?:return|yield|raise|throw|if|while|else|await|case|for|new|import|from|go|defer)\b',line):continue
        if pat.match(line):return 'pass'
    if any(re.search(whole,s) for s in lines):return '?'
    return 'fail'

if __name__=='__main__':
    s='New interfaces introduced:\nType: Function\nName: Read\nPath: lib/r.go\nDescription: read.\n'
    r,=derive(s)
    assert r==dict(origin='appendix',kind='binding',path='lib/r.go',name='Read')
    patch='--- a/lib/r.go\n+++ b/lib/r.go\n@@ -1 +1 @@\n+'
    assert check(r,patch+'func (s S) Read() string {')=='pass'
    assert check(r,patch+'return Read()')=='?'
    assert check(r,patch+'func ReadMore() {')=='fail'
    assert check(r,patch+'// func Read() {')=='?'
    assert check(r,patch.replace('lib/','other/')+'func Read() {')=='?'
    assert check(r,'')=='?'
    assert derive('Call Read().')==[]
    assert derive('Do not create a new file \x60a.rs\x60')==[]
    assert derive('Add a new file \x60a.rs\x60')[0]['kind']=='file'
    assert derive('New interfaces introduced:\nClass Name: View\nFile: lib/v.py\n')[0]['name']=='View'
    print('OK')

