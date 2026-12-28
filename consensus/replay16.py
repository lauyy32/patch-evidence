"""Check all raw hashes and reconstruct the score files in a local data snapshot."""
from lib import *
if __name__=='__main__':
 if not __debug__:raise RuntimeError('Enable assertions')
 for s in ['pilot','stress','outcomes']:check(s)
 for f in ['cases','survey','twins','reduce_input','grade','tables','audit16','verify']:
  print('>>',f,flush=True)
  sp.run([sys.executable,'-B',f+'.py'],check=True)
 for s in ['pilot','stress','outcomes']:check(s)
 print('Rebuilt and verified all frozen files.')
