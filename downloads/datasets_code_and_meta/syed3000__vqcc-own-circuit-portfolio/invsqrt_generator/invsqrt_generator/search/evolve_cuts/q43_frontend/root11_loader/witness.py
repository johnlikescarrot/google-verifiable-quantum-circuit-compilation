"""Low-Toffoli high carry witness from the reachable coefficient/address pairs."""
from transport import *
import numpy as np
def bitvectors(table,n):
    return [int.from_bytes(np.packbits((table>>j&1).astype(np.uint8),bitorder='little').tobytes(),'little')for j in range(n)]
def synth_witness(address,word,wire,work,C,A):
    xs=np.arange(2048);ab=bitvectors(xs>>5,6);hi=bitvectors(C>>9,5);out=bitvectors(A[xs>>5]>>9,1)[0]
    one=(1<<len(xs))-1;fixed=[one]+ab+hi;fq=address+word[9:]
    # Extra address-only helpers can be uncomputed after their inputs return to their original frame.
    rng=random.Random(611);best=None
    for add in range(7):
      for attempt in range(64):
        helpers=[];qs=[];ctx=fixed.copy();wires=fq.copy();prep=[];post=[]
        for j in range(add):
            small=[one]+ab+helpers;smallq=address+work[:j];f=rng.randrange(1,1<<(len(small)-1))<<1;g=rng.randrange(1,1<<(len(small)-1))<<1
            h=parity(small,f)&parity(small,g)
            if not h or f==g:break
            if len(helpers)!=j:break
            helpers.append(h);ctx.append(h);wires.append(work[j]);ops=product(f,g,smallq,work[j]);prep+=ops
            # Capture the pair of occupied controls at the one charged operation.
            i=next(i for i,z in enumerate(ops)if z.startswith('CCX'));cs=ops[i].split()[1:3]
            post=ops[:i]+[f'HMR q{work[j]} b60',f'CZ {cs[0]} {cs[1]} if b60']+ops[:i][::-1]+post
        q=[(v,(i,)) for i,v in enumerate(ctx)]+[(ctx[i]&ctx[j],(i,j))for i in range(1,len(ctx))for j in range(1,i)]
        fit=linear([a for a,b in q],out)
        if fit is None:continue
        hmr=['HMR q%d b58'%wire,'PUSH_CONDITION if b58']+prep[:]
        for index,(_,t) in enumerate(q):
            if not (fit>>index)&1:continue
            sites=[wires[i-1]for i in t if i];hmr.append('NEG'if not sites else ('Z 'if len(sites)==1 else 'CZ ')+' '.join(f'q{w}'for w in sites))
        hmr+=post+['POP_CONDITION']
        try:aff,pr=search(ctx,out,218+attempt)
        except ValueError:continue
        load=prep+form(aff,wires,wire)
        for f,g in pr:load+=product(f,g,wires,wire)
        load+=post
        cost=sum(z.startswith('CCX')for z in load)+.5*sum(z.startswith('CCX')for z in hmr)
        if best is None or cost<best[0]:best=cost,hmr,load
      if best is not None and best[0]<1.5*(add+1)+2:break
    if best is None:raise ValueError('No witness fit')
    return best[1:]
