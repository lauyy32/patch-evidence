from pathlib import Path
import json,concurrent.futures,subprocess,shutil
repos={
 'ajv':['6.12.6','8.0.0','8.12.0','8.21.0'],
 'jsonschema':['1.3.0','1.4.0','1.4.1','1.5.0'],
 '@cfworker/json-schema':['1.12.0','2.0.0','3.0.0','4.2.0'],
 '@exodus/schemasafe':['1.0.0','1.1.0','1.2.0','1.3.0'],
 '@hyperjump/json-schema':['1.4.0','1.8.0','1.13.0','1.18.2'],
 'json-schema-library':['11.0.0','11.2.0','11.4.0','11.6.16'],
 'z-schema':['12.0.0','12.2.0','12.5.0','12.10.0']}
def run(x):
 name,ver=x;key=name.replace('/','_')+'-'+ver
 d=Path('modules')/key;d.mkdir(exist_ok=True,parents=True)
 pkg=d/'package.json'
 pkg.write_text(json.dumps({'private':True,'dependencies':{name:ver}}))
 with (d/'install.log').open('wb') as f:
  r=subprocess.run([shutil.which('npm'),'install' if not (d/'package-lock.json').exists() else 'ci','--registry=https://registry.npmjs.org','--no-audit','--ignore-scripts','--no-fund','--fetch-retries=1','--fetch-timeout=35000'],cwd=d,stdout=f,stderr=f)
 print(key,r.returncode,flush=True)
if __name__=='__main__':
 with concurrent.futures.ThreadPoolExecutor(4) as pool:list(pool.map(run,[(n,v) for n,vs in repos.items() for v in vs]))
