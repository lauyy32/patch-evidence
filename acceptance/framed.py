from fold import *
def drive(arm,files):
  buf=io.BytesIO()
  with tarfile.open(fileobj=buf,mode='w') as t:
   for p,b in files.items():
    if p not in ['grid_worker.py',arm+'.py'] and not p.endswith('.whl'):continue
    f=tarfile.TarInfo(p if p!=arm+'.py' else 'module');f.size=len(b);t.addfile(f,io.BytesIO(b))
  script='set -e; cd /tmp; tar xf -; python -m pip install --no-cache-dir --no-index -t /libdeps/p legacy/*.whl >&2; cp module /libdeps/p/sklearn/linear_model/logistic.py; export PYTHONPATH=/libdeps/p OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1; python -B grid_worker.py 1; python -B grid_worker.py -1'
  args=['docker','run','--rm','--network','none','--read-only','--cap-drop','ALL','--security-opt','no-new-privileges','--user','65534:65534','--memory','1600m','--cpus','2','--pids-limit','90','--tmpfs','/tmp:rw,nosuid,nodev,size=700m','--tmpfs','/libdeps:rw,exec,nosuid,nodev,size=450m,mode=1777','-i','--entrypoint','sh',image,'-c',script]
  with open('ext-'+arm+'.log','wb') as err:
   lines=sp.run(args,input=buf.getvalue(),stderr=err,stdout=sp.PIPE,timeout=150,check=True).stdout.splitlines()
  a,b=[line for line in lines if line.startswith(b'[{"seed":')]
  print(arm,'other lines',len(lines)-2,flush=True)
  return [json.loads(a),json.loads(b)[::-1]]
