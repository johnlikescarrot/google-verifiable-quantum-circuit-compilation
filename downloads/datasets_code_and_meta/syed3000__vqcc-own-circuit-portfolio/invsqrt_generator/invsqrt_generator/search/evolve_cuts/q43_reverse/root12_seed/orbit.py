from cubesolve import *
def run(nv=4):
    T,F=collect_all({26015,28376});q=T[28376][0];H=T[26015][0][35]
    vec={7:H,35:q[7],30:q[30],32:q[32]};vec.update({j:q[j]for j in [15,14,12][:nv-4]});keys=list(vec)
    def bits(z):return np.unpackbits(np.frombuffer(z.to_bytes(512,'little'),np.uint8),bitorder='little')
    core={j:q[j]for j in [9,10,15,20,28,31,33] if j not in keys}
    for mask in range(1,1<<nv):
        # A single kernel vector describes all linear encodings, irrespective of output-basis changes.
        pos=keys[(mask&-mask).bit_length()-1];sel={j:vec[j]^(vec[pos]if mask>>i&1 else 0)for i,j in enumerate(keys)if j!=pos}
        k={**core,**sel};m=np.array([bits(v)for v in k.values()]);_,I,J=np.unique(m.T,axis=0,return_index=True,return_inverse=True);J=J.ravel();yy=bits(vec[pos]);bad=np.count_nonzero(yy!=yy[I][J]);print('kernel',mask,'cache',pos,'care',len(I),'collisions',bad,flush=True)
        if not bad:
            B=Basis();B.add(F,())
            for z,y in k.items():B.add(y,z)
            order=[z for z in B.src if z!=()];X=[pack(bits(v)[I])for v in [F,vec[pos]]+[k[j]for j in order]]
            output=HERE/f'orbit{nv}_{mask}.txt';rows=[str(len(order))]+[' '.join(hex((t>>(64*j))&(2**64-1))[2:]for j in range(3)) for t in X];output.write_text('\n'.join(rows)+'\n')
            (HERE/f'orbit{nv}_{mask}.json').write_text(json.dumps(dict(kernel=mask,pivot=pos,order=order,care=len(I)))+'\n')
if __name__=='__main__':run(int(sys.argv[1]) if len(sys.argv)>1 else 4)
