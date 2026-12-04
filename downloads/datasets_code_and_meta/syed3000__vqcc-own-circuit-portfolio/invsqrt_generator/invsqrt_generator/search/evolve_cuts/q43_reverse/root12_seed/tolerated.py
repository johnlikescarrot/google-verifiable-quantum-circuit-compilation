"""Look for an affine replacement of a paid gate on the exact subset where its error matters."""
from retained import *
from seedfit12 import pack
p=(ROOT/'phase_agent/invsqrt.kmx').read_text().splitlines()
def sim(q,lo,hi,flip=0):
    q=q.copy()
    for r in range(lo,hi+1):
        o=scan.parse_line(p[r-1]);j=o.qs
        if o.name=='CX':q[j[1]]^=q[j[0]]
        elif o.name=='X':q[j[0]]^=(1<<4096)-1
        elif o.name=='CCX':q[j[2]]^=(q[j[0]]&q[j[1]])^(((1<<4096)-1)if r==flip else 0)
        elif o.name=='HMR':q[j[0]]=0
    return q
def seed(q):
    bits=[q[k]for k in (40,41,39,38,37)]
    vs=[np.unpackbits(np.frombuffer(b.to_bytes(512,'little'),np.uint8),bitorder='little').astype(np.int64) for b in bits]
    return sum(v*(1<<i)for i,v in enumerate(vs[:4]))-16*vs[4]
def run():
    n=np.arange(1<<20,1<<22);vv=np.sqrt(16*n).astype(np.int64)-4096
    m=np.load(ROOT/'q43_campaign'/'coarse_allowed_0.npy',mmap_mode='r');allowed=np.ones(4096,'u8')*np.uint64(2**33-1)
    np.bitwise_and.at(allowed,vv,m);del m
    rows=[r for r in range(3674,3786)if p[r-1].startswith('CCX')];mat,F=collect_all(set(rows+[3674]));flags=mat[3674][0]
    orig=seed(sim(flags,3674,3785))
    for row in rows:
        flip=seed(sim(flags,3674,3785,row));dx=flip-orig
        ok=(abs(dx)<=16)&((allowed>>np.clip(dx+16,0,32).astype('u8')&1)>0)
        must=pack(~ok);q=mat[row][0];o=scan.parse_line(p[row-1]);g=q[o.qs[0]]&q[o.qs[1]]
        B=Basis();B.add(F&must,());
        for j in [0,10,11,12,13,14,15,16,17,18,19,20,21,26,27,28,29,30,31,32,33,34,35,36,37,38,39,40,41,42]:
            if j!=o.qs[2]:B.add(q[j]&must,(j,))
        rep=B.sol(g&must)
        print(row,'care',must.bit_count(),'wrong on zero',int((must&g).bit_count()),'free',rep)
if __name__=='__main__':run()
