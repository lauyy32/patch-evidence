"""Post-hoc mechanism checks. Do not pool with the source-voting trial."""
from launch import D, IMAGE, live, Path, FunctionType, sys, subprocess, json

CARDS={
'sqlfluff__sqlfluff-7615': '''
CASES = [('colname',' :: text'), ('colname','::text'), ('x','::int'), ('flag','')]
def probe(case):
    from sqlfluff.core.templaters import PlaceholderTemplater
    name, cast = case
    query = 'SELECT :' + name + cast
    tpl = PlaceholderTemplater(override_context={'param_style':'colon',name:'17'})
    result, _ = tpl.process(in_str=query, fname='test')
    return str(result), 'SELECT 17' + cast
''',
'raullenchai__rapid-mlx-227': '''
CASES = [([32], ['','A']), ([32,33],['','AB']),
         ([151667,32,151668,33],['A','B']), ([151667,32],['A',''])]
def probe(case):
    from vllm_mlx.output_router import Channel, OutputRouter
    ids, expected = case
    words = {151667:'<think>',151668:'</think>',32:'A',33:'B'}
    class Tokenizer:
        def get_vocab(self):
            return {v:k for k,v in words.items()}
        def decode(self, ids, **kwargs):
            return ''.join(words[i] for i in ids)
    router = OutputRouter.from_tokenizer(Tokenizer())
    if router is None:
        return 'unsupported', expected
    events = {Channel.REASONING:'', Channel.CONTENT:''}
    for token in ids:
        out = router.feed(token)
        if out is not None and out.channel in events:
            events[out.channel] += out.text
    return [events[Channel.REASONING],events[Channel.CONTENT]], expected
'''
}

def mechanism(t):
    return CARDS[t],4,0

def execute(local,cache):
    cache.mkdir(parents=True,exist_ok=True)
    assert subprocess.check_output(['docker','image','inspect','patch-evidence19:final','--format','{{.Id}}']).decode().strip()==IMAGE
    run=FunctionType(live.launch.__code__,dict(vars(live),amplify=mechanism),argdefs=(None,))
    pools=live.read('pools')
    output=[]
    for t in CARDS:
        qs=[q for v in pools[t]['target'].values() for q in v]
        run((t,qs),local,cache)
        output.append(json.loads((cache/(t+'.json')).read_bytes()))
    with (cache/'diagnostic.json').open('x',encoding='utf8') as f:
        json.dump(output,f,sort_keys=True)

if __name__ == '__main__':
    execute(*map(Path,sys.argv[1:]))
