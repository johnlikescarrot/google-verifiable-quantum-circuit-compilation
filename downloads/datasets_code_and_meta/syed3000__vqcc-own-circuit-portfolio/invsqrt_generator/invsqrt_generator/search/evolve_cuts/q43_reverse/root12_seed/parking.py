from map import *
from collections import Counter
from importlib import import_module
sys.path.insert(0,str(HERE.parent));from bank import Basis
def price():
    c=Counter();strict=Counter();blocks=[];bz=[];active=False;empty=False
    def visit(r,o,q,b,rr,cm,F):
        nonlocal active,empty
        if not (26016<=r<28376):return
        if o.name not in ('HMR','CCX','CSWAP','SWAP','CX','X'):return
        zeros=[j for j,v in enumerate(q)if v==0];strict[len(zeros)]+=1
        if zeros:
            rank=43-len(zeros)
        else:
            B=Basis();B.add(F,())
            for i,y in enumerate(q):B.add(y,i)
            rank=len(B.src)-1
        c[(bool(zeros),rank)]+=1
        full=rank==43
        if full!=active:
            blocks.append((r,full));active=full
        if (not zeros)!=empty:
            bz.append((r,not zeros));empty=not zeros
    scan.run(4096,1833,visit);print('zero counts',dict(strict),'rank43',c[(False,43)],'intervals',blocks,'zero-free regions',len(bz)//2,flush=True)
if __name__=='__main__':price()
