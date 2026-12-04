from bank_kernel import *
import functools
pins=[7,9,10,13,15,19,20,28,30,31,32,33,34,40,41]
def get():
    snaps,F=collect_all({28566,28610,28618,28633});q=snaps[28566][0];full=F
    mat=np.array([np.unpackbits(np.frombuffer(q[j].to_bytes(512,'little'),np.uint8),bitorder='little') for j in pins])
    uniq=np.unique(mat.T,axis=0,return_index=True)[1]
    def comp(y):return pack(np.unpackbits(np.frombuffer(y.to_bytes(512,'little'),np.uint8),bitorder='little')[uniq])
    K={j:comp(q[j])for j in pins};F=comp(F)
    cube=[comp(snaps[28610][0][j]) for j in (7,28)]+[comp(snaps[28618][0][31])]
    return K,F,cube,comp(snaps[28633][0][35]),len(uniq)
def nf_func(b):
    pairs=[(a-1,z[0])for a,z in sorted(b.b.items(),reverse=True)]
    def nf(x):
        for j,z in pairs:
            if (x>>j)&1:x^=z
        return x
    return nf
def atoms(V,p):
    delta=0
    for ix,z in enumerate(V):
        if p>>ix&1:delta^=z
    return delta
def run():
 K,F,cube,target,ncare=get()
 B=Basis();B.add(F,'one')
 for k,v in K.items():B.add(v,k)
 keys=[k for k in B.src if k!='one'];vec=[K[k]for k in keys];n=len(keys)
 print('care',ncare,'vars',n,keys,flush=True)
 rep=[B.sol(z)for z in cube];print('cube',rep,flush=True)
 allx=[0]
 for x in vec:allx += [z^x for z in allx]
 uvals=sorted(range(1,1<<n),key=lambda j:(j.bit_count(),j));targetcols=None
 for which in range(1,8):
    # All GL(3) choices with this outer factor alter the cubic only by its products with affine forms.
    subset=[j for j in range(1,8)if j!=which];a=subset[0];b=next(j for j in subset if j!=a and j!=(which^a))
    A=atoms(cube,a);D=atoms(cube,b);C=atoms(cube,which)
    Y=target^(A&D&C)
    base=Basis();base.add(F,('c',))
    for j,k in enumerate(keys):base.add(vec[j],('lin',k))
    base.add(C,('cubic-lin',))
    for j,k in enumerate(keys):base.add(C&vec[j],('inner',k))
    norm=nf_func(base);yt=norm(Y)
    pair=[[norm(x&z)for z in vec] for x in vec]
    hit=base.sol(Y)
    if hit:print('SOL TWO',which,hit);return
    for u in uvals:
       R=Basis();ij=[ix for ix in range(n)if u>>ix&1]
       for j in range(n):R.add(reduce(xor,[pair[i][j]for i in ij]),j)
       v=R.sol(yt)
       if v is None:continue
       U=allx[u];V=atoms(vec,sum(1<<j for j in v));extra=base.sol(Y^(U&V))
       sol=dict(cube=rep,perm=[a,b,which],u=[keys[j]for j in ij],v=[keys[j]for j in v],extra=extra,care=ncare)
       print('SOL THREE',sol,flush=True);return sol
    print('no outer',which,flush=True)
if __name__=='__main__':run()
