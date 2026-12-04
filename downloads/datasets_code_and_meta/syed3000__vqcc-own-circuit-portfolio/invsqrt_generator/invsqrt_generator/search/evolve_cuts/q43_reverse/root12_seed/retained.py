"""Search exact inverse seed HMR elimination using the carry witnesses of the preceding row."""
from map import *
from operator import xor
from functools import reduce
sys.path.insert(0,str(HERE.parent));from bank import Basis
from seedfit12 import decompose
def collect_all(rows):
    n=np.ceil((4096+np.arange(4096))**2/16).astype(np.int64)
    x=np.where(n<=3133452,n,(n+3)//4).astype(np.uint64)
    assert np.array_equal(np.sqrt(16*np.where(n<=3133452,x,4*x)).astype(int)-4096,np.arange(4096))
    import inspect
    code=inspect.getsource(scan.run)
    z=code.index('    xs =');w=code.index('    assert len(xs)',z)
    env={**scan.__dict__,'ALLXS':x}
    exec(code[:z]+'    xs=ALLXS\n'+code[w:],env)
    snaps={}
    def visit(row,op,q,b,rec,cm,full):
        if row in rows:snaps[row]=(q.copy(),b.copy())
    env['run'](len(x),81982,visit)
    return snaps,(1<<len(x))-1

def basis(sig,one,deg=2):
    B=Basis();B.add(one,())
    for k,y in sig.items():B.add(y,(k,))
    if deg>=2:
        for i,j in itertools.combinations(sig,2):B.add(sig[i]&sig[j],(i,j))
    return B
class Search:
 def __init__(self):
    rows=[28209,28262,28275,28282,28327,28362,28210,28217,28224]
    mat,self.F=collect_all(rows);q=mat[28262][0];self.sig={i:q[i]for i in range(43)}
    for w,r in [(26,28210),(19,28217),(34,28224)]:self.sig[w]=mat[r][0][w]
    self.out=mat[28362][0];self.retire=[13,19,26,34,39,40,41] # 39 old partial overwritten by !r0.
    self.targets={f'b{b}':mat[r][0][w]for b,r,w in [(55,28327,34),(56,28275,34),(57,28282,19)]}
    self.targets['r0']=self.out[39]
    self.base=[i for i in [12,14,15,0,9,10,16,17,18,20,21,27,28,29,31,33,37,38] if i not in self.retire]
    self.base.extend([i for i in [7,22,23,24,25,30,32] if i not in self.retire])
 def solve(self):
    sig={i:self.sig[i] for i in self.base+self.retire}
    b=basis(sig,self.F);print('pay extern',{name:None if (s:=b.sol(t))is None else len(decompose(s)['pairs']) for name,t in self.targets.items()})
    if (sol:=b.sol(self.out[39]))is None:
        print('r0 no quadratic');return
    print('r0',decompose(sol))
    sig[35]=self.out[39]
    nxt=self.retire.copy()
    while nxt:
        for w in nxt:
            s=basis({k:v for k,v in sig.items()if k!=w},self.F).sol(sig[w])
            if s is not None:break
        else:break
        print('erase',w,'pairs',len(decompose(s)['pairs']))
        del sig[w];nxt.remove(w)
    print('left',nxt)
if __name__=='__main__':Search().solve()
