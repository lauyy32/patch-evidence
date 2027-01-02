"""Generation and old tests only. Run in a data directory prepared by prepare.py."""
from meter import *
import sys,urllib.request,ast,re,textwrap
sys.path.insert(0,str(here.parent))
from convergence.policy import decide
cut=0.42287372078754054
model='qwen2.5-coder:7b'
url='http://127.0.0.1:11434/api/'
def prompt(x):
    lines=x['base'].splitlines()
    s,e=x['start'],x['end']
    return ("Fix this Python bug. Output ONLY the replacement for the marked lines between <fix> and </fix>. "
            "Keep the original indentation. Do not repeat surrounding lines or explain.\nIssue: "+
            x['issue'][:740]+'\nFile: '+x['path']+'\n'+
            '\n'.join(lines[max(0,s-12):s])[-840:]+'\n<bug>\n'+'\n'.join(lines[s:e])+
            '\n</bug>\n'+'\n'.join(lines[e:e+8])[:460]+'\nAnswer using <fix>...</fix> only.')
def infer(prompt,seed):
    start=clock()
    body=json.dumps(dict(model=model,stream=False,keep_alive='1h',prompt=prompt,
            options=dict(temperature=.6,seed=seed,num_ctx=1536,num_predict=80,stop=['</fix>']))).encode()
    attempts=[]
    for _ in range(2):
        try:
            r=json.load(urllib.request.urlopen(url+'generate',body,timeout=120))
            result=r['response']
            attempts.append({k:v for k,v in r.items() if k not in ('context','response','model')})
            break
        except (ValueError,OSError,KeyError) as exc:
            attempts.append({'exception':type(exc).__name__})
            result=''
    return dict(seconds=clock()-start,attempts=attempts,seed=seed,output=sha(result)),result
def edit(x,ans):
    ans=ans.split('<fix>')[-1].split('</fix>')[0].strip('\n\r')
    ans=re.sub(r'^\s*\x60{3}(python|py)?\s*\n','',ans).split(chr(96)*3)[0].rstrip()
    if not ans.strip():return 'empty',None,None
    lines=x['base'].splitlines(keepends=True)
    s,e=x['start'],x['end']
    old=''.join(lines[s:e])
    indent=re.match('[ \t]*',old)[0]
    new=textwrap.indent(textwrap.dedent(ans),indent)+'\n'
    src=''.join(lines[:s])+new+''.join(lines[e:])
    if src.strip()==x['base'].strip():return 'unchanged',None,None
    try:ast.parse(src)
    except (ValueError,SyntaxError):return 'syntax',None,None
    bag=set()
    for sign,block in [('-',old),('+',new)]:
        for ln in block.splitlines():
            words=re.findall(r'\w+|==|!=|>=|<=|[^\s\w]',ln)
            bag.update((sign,w) for w in words)
            bag.update((sign,w,v) for w,v in zip(words,words[1:]))
    return 'valid',src,bag
def grade(z):
    return 1 if z['code']==0 else -1 if z['code'] in (1,2) else 0
def policies(gen,test):
    return dict(unpruned=decide(gen,test,cut,prune=False),
                **{'k'+str(k):decide(gen,test,cut,schedule=(k,)) for k in range(1,9)})
def run(x,box):
    i=x['id'];slots=[];edits=[];sources={};checks={};ids={}
    start=clock()
    p=prompt(x)
    def gen(j):
        assert j==len(slots)
        z,answer=infer(p,30001+j)
        status,src,bag=edit(x,answer)
        key=None
        if src is not None:
            key=sha(src);sources[key]=src
        z.update(status=status,key=key,atoms=sorted(ids.setdefault(a,len(ids)) for a in sorted(bag)) if bag is not None else None)
        slots.append(z);edits.append(bag)
        return bag
    def check(j):
        k=slots[j]['key']
        if k not in checks:
            checks[k]=box.check(i,x['old'],{x['path']:sources[k]})
        return grade(checks[k])
    main=decide(gen,check,cut)
    wall=clock()-start
    live_keys=list(checks)
    for j in range(len(slots),8):gen(j)
    for j,s in enumerate(slots):
        if s['key']:check(j)
    plans=policies(edits.__getitem__,check)
    assert plans['unpruned'][:2]==main[:2]
    save('candidates/'+i,sources)
    append('lock.jsonl',dict(id=i,prompt=sha(p),slots=slots,checks=checks,live_keys=live_keys,
          online=wall,total=clock()-start,plans=dict(main=main,**plans)))
if __name__=='__main__':
    Path('candidates').mkdir(exist_ok=True)
    box=Box()
    meta=next(x for x in json.load(urllib.request.urlopen(url+'tags'))['models'] if x['name']==model)
    append('setup.jsonl',dict(boot=box.boot,model=meta['name'],digest=meta['digest'],ollama=json.load(urllib.request.urlopen(url+'version'))['version']))
    done={r['id'] for r in rows('lock.jsonl')}
    for i in load('eligible.json'):
        if i not in done:run(load('inputs/'+i),box)
    box.close()
