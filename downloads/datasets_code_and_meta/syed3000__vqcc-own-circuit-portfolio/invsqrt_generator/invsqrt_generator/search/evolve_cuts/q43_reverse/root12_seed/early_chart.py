"""Project free late-product signals into the exact root-recovery care table."""
from cubesolve import *
def run():
    p=scan.SRC.read_text().splitlines()
    rs=[r for r in range(28007,28567)if p[r-1].startswith(('CCX ','HMR ','SWAP ','CSWAP '))]
    t,F=collect_all(set(rs)|{28566});q=t[28566][0]
    mat=np.array([np.unpackbits(np.frombuffer(q[j].to_bytes(512,'little'),np.uint8),bitorder='little') for j in pins])
    _,I,J=np.unique(mat.T,axis=0,return_index=True,return_inverse=True);J=J.ravel()
    def extend(x):
        A=np.unpackbits(np.frombuffer(x.to_bytes(512,'little'),np.uint8),bitorder='little')
        return pack(A[I][J])
    b=Basis();seen=Basis();pure=Basis();pure.add(F,('one',))
    for j in pins:pure.add(q[j],('base',j))
    extra=[]
    for r in rs:
     q=t[r][0]
     for j,x in enumerate(q):
        if seen.sol(x)is not None:continue
        seen.add(x,())
        yy=x^extend(x);ww=b.sol(yy)
        if ww is None:b.add(yy,(r,j,x));continue
        z=x
        for a,k,v in ww:z^=v
        if pure.sol(z)is not None:continue
        rec=[(r,j)]+[(a,k)for a,k,v in ww];pure.add(z,rec);extra.append((z,rec))
    print('extra pure root signals',len(extra),[rec for z,rec in extra],flush=True)
    return extra
if __name__=='__main__':run()
