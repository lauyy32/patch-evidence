"""Send the unchanged command as a tar member for long Windows command lines."""
import execute as e
import subprocess,sys,io,tarfile
from freeze import check
class Transport:
 PIPE=subprocess.PIPE
 @staticmethod
 def run(argv,**kw):
  if len(subprocess.list2cmdline(argv))>=32760:
   header=e.cmd('')[-1]
   assert argv[-1].startswith(header) and argv[:-1]==e.cmd('')[:-1]
   body=argv[-1][len(header):]
   buf=io.BytesIO(kw['input'])
   with tarfile.open(fileobj=buf,mode='a') as t:e.taradd(t,'run-fixed.sh',body)
   kw['input']=buf.getvalue()
   argv=e.cmd('. ./run-fixed.sh')
  return subprocess.run(argv,**kw)
if __name__=='__main__':
 stage=sys.argv[1];assert stage in ('blind','confirm')
 check('protocol')
 if stage=='confirm':check('prediction')
 e.sp=Transport
 ix=e.read(e.W/'index.json')
 with e.cf.ThreadPoolExecutor(3) as pool:
  list(pool.map(lambda t:e.run(t,stage),sorted(ix,key=lambda t:-len(ix[t]['arms']))))
