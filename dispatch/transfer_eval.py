"""Compare the same eligible candidates with shared reusable model outputs."""
from report import *
def run():
    labels={x['id']:int(x['solved']=='1') for x in table('solved.csv.gz')}
    repo={x['task']:x['repo'] for x in table('longtail_lock.csv.gz')}
    raw=table('family_picks.csv.gz')
    panels=defaultdict(lambda:defaultdict(list))
    for x in raw:
        z={m:labels.get(x[m],0) for m in list(x)[4:]}
        for tag in ('all',x['provider'],x['model']):
            panels[tag][repo[x['task']]].append(z)
    out=[]
    for g,groups in sorted(panels.items()):
        for a in ('outside','all'):
            for m in ('first','self_ao',a+'_ao',a+'_ptv',a+'_ht',a+'_j',a+'_sct',a+'_omit',a+'_spectral',a+'_length',a+'_words',a+'_api'):
                out.append(compare(groups,a+'_ao',m,group=g))
    write('reference.csv',out)
if __name__=='__main__':run()
