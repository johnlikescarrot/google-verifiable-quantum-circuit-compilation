"""Independent NumPy validation for the C++ special-column search checkpoints."""
import numpy as np
from pathlib import Path
import sys

def check(path,checkpoint=None):
 p=Path(path);rows=p.read_text().splitlines();B,N=map(int,rows[0].split());target=np.array(list(map(int,rows[1].split())),np.uint32);live=np.array(list(map(int,rows[2].split())),np.uint32);R=np.array(list(map(int,rows[3].split()))+[0],np.uint32);old=np.array(list(map(int,rows[4].split())),np.uint8)
 data=[x.split() for x in rows[5:]];assert len(data)==N
 mask=np.array([int(x[0]) for x in data],np.uint32);UV=np.array([[int(x[1]),int(x[2])] for x in data],np.uint8);u=np.array([[int(y) for y in x[3]] for x in data],bool);v=np.array([[int(y) for y in x[4]] for x in data],bool)
 def calculate(UV,R):
  pred=np.zeros((B,16),np.uint32)
  for q in range(16):
   z=q|16
   for j in range(5):
    if z>>j&1:pred[:,q]^=R[j]
   a=u^np.array([(int(x)&z).bit_count()%2 for x in UV[:,0]],bool)[:,None];b=v^np.array([(int(x)&z).bit_count()%2 for x in UV[:,1]],bool)[:,None]
   pred[:,q]^=np.bitwise_xor.reduce((a&b)*mask[:,None],axis=0)
  errors=np.array([[int(x).bit_count() for x in row] for row in (pred^target[:,None])&live[:,None]])
  return errors
 start=calculate(UV,R);bpath=Path(checkpoint) if checkpoint else p.with_name(p.stem+'_best.txt');b=bpath.read_text().splitlines();cost,step=map(int,b[0].split());uv=np.array([list(map(int,x.split())) for x in b[1:N+1]],np.uint8);rr=np.array(list(map(int,b[N+1].split())),np.uint32);labels=np.array(list(map(int,b[N+2].split())))
 end=calculate(uv,rr);assert end.min(axis=1).sum()==cost==end[np.arange(B),labels].sum();print(p.name,'original_labels_errors',int(start[np.arange(B),old].sum()),'initial_opt_labels_errors',int(start.min(axis=1).sum()),'verified_best',cost,'step',step)
if __name__=="__main__":
 for x in sys.argv[1:]:check(*x.split(":",1))
