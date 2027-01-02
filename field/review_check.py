"""Optional audit requiring the supplied reviewer 1 package, after verifying it."""
from pathlib import Path
import sys
root=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(Path(sys.argv[1])/'code')]+[str(root/p) for p in ['convergence','dispatch','corroboration']]
import verify_all as v
import activity,policy,pools
tokens=activity.load()
dev=v.load_benchmark_items(pools,tokens,policy,True,{'dev'},False,'ptv','geom')
main=v.load_benchmark_items(pools,tokens,policy,False,{'24','25'},False,'ptv','geom')
for peek in (True,False):
    print('tier-vector flag',peek,v.eval_policy_on_set(dev,main,bin_aware=peek,verify_zero_flip=True))
