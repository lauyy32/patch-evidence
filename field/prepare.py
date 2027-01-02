"""Only this harness has access to reference patches."""
import re,tarfile,sys
from meter import *

def parse(diff,read):
    files={}
    for part in re.split(r'(?m)^diff --git ',diff):
        if not part.strip():continue
        path=re.search(r'(?m)^\+\+\+ b/([^\t\n]+)',part)[1]
        assert not path.startswith('/') and '..' not in path.split('/')
        old=read(path).splitlines() if '--- /dev/null' not in part else []
        out=[];cursor=0;coords=[]
        for h in re.split(r'(?m)^@@ -',part)[1:]:
            head,*lines=h.splitlines()
            a=max(0,int(re.split('[, ]',head)[0])-1)
            out+=old[cursor:a];cursor=a
            for s in lines:
                if s.startswith('\\'):continue
                if s.startswith(('-','+')):coords.extend([cursor,cursor+int(s.startswith('-'))])
                if not s.startswith('+'):
                    assert old[cursor]==s[1:]
                    cursor+=1
                if not s.startswith('-'):out.append(s[1:])
        files[path]='\n'.join(out+old[cursor:])+'\n'
    return files,min(coords),max(coords)

def prepare(x):
    ident=x['instance_id'];path=x['path']
    f=Path('src',ident+'.tgz')
    if not f.exists():return dict(id=ident,status='archive')
    with tarfile.open(f) as t:
        members={s.name.partition('/')[2]:s for s in t if s.isfile()}
        def read(p):return t.extractfile(members[p]).read().decode().replace('\r\n','\n')
        base=read(path)
        gold,start,end=parse(x['patch'],read)
        tests,_,_=parse(x['test_patch'],read)
        assert list(gold)==[path] and path not in tests and end>start
        targets=[p for p in tests if p.endswith('.py') and 'test' in p.lower() and not p.endswith(('__init__.py','conftest.py'))]
        old=[p for p in targets if p in members]
        assert targets
        if not old:
            def near(p):return (-len(set(re.findall('[a-z]+',path)) & set(re.findall('[a-z]+',p))),len(p),p)
            old=[min((p for p in members if re.search(r'(^|/)test_.*\.py$|_test\.py$',p)),key=near)]
        new=sorted(set(old+targets))
    return dict(id=ident,status='ready',archive=sha(f.read_bytes()),start=start,end=end,old=old,new=new,
                path=path,base=base,gold=gold,tests=tests,issue=x['problem_statement'])

def main():
    Path('inputs').mkdir(exist_ok=True)
    Path('sealed').mkdir(exist_ok=True)
    box=Box()
    done={x['id']:x for x in rows('pre.log')}
    for x in load('screen.json'):
        i=x['instance_id']
        if i in done and (len(sys.argv)==1 or done[i]['status']=='ok'):continue
        try:r=prepare(x)
        except Exception as exc:r=dict(id=i,status='parse_'+type(exc).__name__)
        if r['status']=='ready':
            gold=r.pop('gold');tests=r.pop('tests')
            src={k:r.pop(k) for k in ('base','issue')}
            save('sealed/'+i,tests)
            save('inputs/'+i,dict(r,**src))
            for label,mods,files,expected in [('oldgreen',r['old'],{},0),('red',r['new'],tests,1),('green',r['new'],dict(tests,**gold),0)]:
                z=r[label]=box.check(i,mods,files)
                if z['code']!=expected or (expected and not z['attempts'][-1]['counts'].get('failed')):
                    r['status']=label;break
            else:r['status']='ok'
        append('pre.log',r)
    box.close()
    print('boot',box.boot)
if __name__=='__main__':main()
