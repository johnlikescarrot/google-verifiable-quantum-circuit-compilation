"""Use intermediate residue-rotation values as free taps for the top output bit."""
from selectors import *
import itertools
def features(vec,grp,root):
    return [reduce(xor,(vec[i]for i in range(len(vec))if m>>i&1),0) for m in grp]
from functools import reduce
from operator import xor
def derive():
    xs,k,n,states=snap();one=(1<<len(xs))-1;pat=lambda v:int.from_bytes(np.packbits(v,bitorder='little').tobytes(),'little')
    K=[pat(k==j)for j in range(11)]
    root=[states[284][j]for j in range(22)];s0=Basis();s0.insert(one,0)
    for w,v in enumerate(root):s0.insert(v,1<<w)
    for j,v in enumerate(K):s0.insert(v,1<<(22+j))
    l,g=route();mat=matrix_rows();qr=[[root[j] for j in range(lane,22,2)] for lane in (0,1)]
    # The physical odd lane retains q21 unchanged. Use a ten-dimensional degree-ten transform there.
    qr[1][10]=0
    z=[features(qr[lane],mat,None) for lane in (0,1)]
    target=(pat(n>>20&1)^pat(n>>21&1)^one)
    glyph=gf4();uniq={}
    for g0 in glyph:uniq[tuple(g0['gates']),tuple(g0['masks']),tuple(g0['post'])]=g0
    glyph=list(uniq.values());best=None
    # At each cyclic residue use an arbitrary affine automorphism of the 8-cycle x -> a*x+b.
    for slope in (1,3,5,7):
      for bias in range(8):
        base=Basis();base.data=s0.data.copy();rowdes=[]
        for lane in (0,1):
            a=[z[lane][((ii-bias)*slope)%8]for ii in range(8)]
            idx=0
            for lvl in range(3):
                d=1<<lvl
                for i in range(8):
                    if i&d:continue
                    f=sum((((((slope*j)%8)>>lvl)&1)^int(i%d<(slope*j)%d))<<j for j in range(11))
                    gate=reduce(xor,(t for k,t in enumerate(K)if f>>k&1),0)
                    delta=gate&(a[i]^a[i+d]);a[i]^=delta;a[i+d]^=delta
                    rowdes.append((lane,idx,i));base.insert(delta,1<<(33+len(rowdes)-1));idx+=1
        for g0 in glyph:
            test=Basis();test.data=base.data.copy();rr=[]
            for lane in (0,1):
                b0,b1=z[lane][8:10]
                for j,(gi,mask) in enumerate(zip(g0['gates'],g0['masks'])):
                    f=reduce(xor,(u for i,u in enumerate(K)if mask>>i&1),0)
                    bi=b0 if gi==0 else b1 if gi==1 else b0^b1
                    dl=f&bi
                    if gi in (1,2):b0^=dl
                    if gi in (0,2):b1^=dl
                    rr.append((lane,j));test.insert(dl,1<<(33+len(rowdes)+len(rr)-1))
            co=test.express(target)
            if co is not None:
                res=dict(slope=slope,bias=bias,gf=g0,taps=[j for j in range(63)if co>>j&1])
                if best is None or len(res['taps'])<len(best['taps']):best=res
    print('GF options',len(glyph),'free tap',best,flush=True);(H/'tap_forward.json').write_text(json.dumps(best,indent=1))
if __name__=='__main__':derive()
