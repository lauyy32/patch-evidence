"""The default Docker tmpfs cannot load native wheel libraries. Give only /libdeps a library mount."""
import runpy,sys,subprocess
import execute
original=subprocess.run
def with_libraries(argv,**kw):
 assert argv[-1].endswith('PYTHONPATH=/tmp/p python ref.py')
 cmd=argv[:-1]+[argv[-1].replace('/tmp/p','/libdeps/p')]
 i=cmd.index('-i')
 cmd[i:i]=['--tmpfs','/libdeps:rw,exec,nosuid,nodev,size=120m,mode=1777']
 return original(cmd,**kw)
if __name__=='__main__':
 execute.subprocess.run=with_libraries
 sys.argv=['freeze.py','outputs']
 runpy.run_path('freeze.py',run_name='__main__')
