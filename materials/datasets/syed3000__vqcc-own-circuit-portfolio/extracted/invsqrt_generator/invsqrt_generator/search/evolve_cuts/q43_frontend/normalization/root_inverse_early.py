"""Synthesize the final two root restoration digits on their physical Q43 boundary."""
from root_chart import *
import kickmix as km,hashlib
from itertools import product
def picks():
    b,nt,t,ops,_,out=derive(2);s=C([b.g[0]]+out);d,g=close(s,t,[],12);assert d==len(t.g)==11
    terminal=C([b.g[0]]+b.g[1:]);extra=C(terminal.g);axes=[]
    for v in s.g+[row[-1] for row in g]:
        if extra.add(v):axes.append(v)
    assert len(axes)==4
    allm=[0]
    for v in axes:allm.extend([v^x for x in allm])
    # Restricting the subspace to an axis-aligned complement here only offers 4! orders.
    def solve(left):
        if not left:return []
        for i,v in enumerate(left):
            others=left[:i]+left[i+1:];pool=b.g[1:]+others;B=Basis();B.insert(b.g[0],1)
            labels=[()]
            for j,x in enumerate(pool):
                labels.append((j,));B.insert(x,1<<(len(labels)-1))
            for p,q in combinations(range(len(pool)),2):
                labels.append((p,q));B.insert(pool[p]&pool[q],1<<(len(labels)-1))
            w=B.express(v)
            if w is None:continue
            trail=solve(others)
            if trail is not None:return [(v,pool,[labels[j]for j in range(len(labels))if w>>j&1])]+trail
        return None
    order=solve(axes)
    if order is None:
        # A different reversible XOR basis of the four garbage coordinates may be cheaper to measure.
        for subset in combinations(allm[1:],4):
            if len(C(terminal.g+list(subset)).g)!=11:continue
            order=solve(list(subset))
            if order:axes=list(subset);break
    print('arithmetic ANDs',len(g),'free HMR schedule',None if order is None else len(order),flush=True);return b,s,g,axes,order
def samples2(seed=98218):
    rng=np.random.default_rng(seed);xs=np.r_[sample(),rng.integers(1,3133453,5000)]
    # Across upper-six-bit patterns every lower bit varies independently in several exponent classes.
    for k in range(7):
        lo=1<<(20-2*k);hi=min(3133453,1<<(22-2*k));xs=np.r_[xs,rng.integers(lo,hi,2048)]
    return xs.astype(np.uint64)
def physical(parent,source,xs):
    full=source.read_text().splitlines();left=full.index('X q19',full.index('CZ q14 q15 if b1',full.index('CCX q14 q15 q19',36000))) if False else 0
    old=oplines;seq=old[37148:37373];start=next(j for j,s in enumerate(full)if s==seq[0] and full[j:j+len(seq)]==seq);end=start+len(seq)
    p=km.Simulator(len(xs),seed=45182);w=[km.q(j)for j in range(43)];p.write_across_shots(w,((xs[None,:]>>np.arange(43,dtype=np.uint64)[:,None])&1).astype(bool))
    p.do(km.Circuit('\n'.join(full[:start])));qa=p.read_across_shots(w);p.do(km.Circuit('\n'.join(full[start:end])));qb=p.read_across_shots(w)
    pack=lambda z:int.from_bytes(np.packbits(z,bitorder='little').tobytes(),'little')
    return [pack(z)for z in qa],[pack(z)for z in qb],full,start,end,pack
def xorsteps(mask,t):
    return [f'CX q{j} q{t}'for j in range(43)if mask>>j&1]+([f'X q{t}'] if mask>>43&1 else [])
def canonical(vals,one):
    w=vals.copy();g=[]
    for j,v in enumerate(w):
        if v&1:w[j]^=one;g.append(f'X q{j}')
    col=0
    for p in range(one.bit_length()-1,-1,-1):
        i=next((j for j in range(col,43)if w[j]>>p&1),None)
        if i is None:continue
        if col!=i:w[i],w[col]=w[col],w[i];g.append(f'SWAP q{i} q{col}')
        for j in range(43):
            if j!=col and w[j]>>p&1:w[j]^=w[col];g.append(f'CX q{col} q{j}')
        col+=1
        if col==43:break
    return w,g
def build(parent,tag):
    b,s,gs,axes,order=picks()
    if order is None:return None
    xs=samples2();a,z,full,lo,hi,pack=physical(parent,parent,xs)
    k=(21-(np.searchsorted(1<<np.arange(23),xs,side='right')-1))//2;n=xs<<(2*k.astype(np.uint64));vals=(n>>16).astype(np.int64)-16;one=(1<<len(xs))-1
    lift=lambda t:pack(np.array([(t>>int(v))&1 for v in vals],np.uint8))
    p=Basis();p.insert(one,1<<43)
    for j,v in enumerate(a):p.insert(v,1<<j)
    print('raw inferred initial top chart',sum(p.express(lift(f))is not None for f in s.g),len(s.g))
    free=[j for j,u in enumerate(a)if not u];tmp1,tmp2=free[:2];scratch=free[2:7];prog=[];q=a.copy()
    def fresh(u,v,tgt):
        u1=p.express(u);v1=p.express(v);assert u1 is not None and v1 is not None
        before=xorsteps(u1,tmp1)+xorsteps(v1,tmp2);prog.extend(before+[f'CCX q{tmp1} q{tmp2} q{tgt}']+before[::-1]);q[tgt]=u&v;p.insert(u&v,1<<tgt)
    for idx,(_,u,v,w)in enumerate(gs):fresh(lift(u),lift(v),scratch[idx])
    fresh(pack((k&1).astype(np.uint8)),pack((k>>1&1).astype(np.uint8)),scratch[4])
    print('target chart in AND program',sum(p.express(v)is not None for v in z),len(z))
    assert all(p.express(v)is not None for v in z)
    free_out=[j for j,u in enumerate(z)if not u];target=z.copy();wmap={}
    for v,j in zip(axes,free_out):target[j]=lift(v);wmap[v]=j
    for v in b.g[1:]:wmap[v]=z.index(lift(v))
    a0,p0=canonical(q,one);a1,p1=canonical(target,one);assert a0==a1
    prog+=p0+p1[::-1]
    for j,(v,src,rules)in enumerate(order):
        m=28000+j;prog+=[f'HMR q{wmap[v]} b{m}',f'PUSH_CONDITION if b{m}']
        for rule in rules:
            wires=[wmap[src[k]]for k in rule]
            prog.append('NEG' if not wires else f'Z q{wires[0]}' if len(wires)==1 else f'CZ q{wires[0]} q{wires[1]}')
        prog+=['POP_CONDITION']
    full[lo:hi]=prog;dest=H/tag;dest.mkdir(exist_ok=True);body='\n'.join(full)+'\n';(dest/'invsqrt.kmx').write_text(body);km.Circuit(body).to_file(str(dest/'invsqrt.kmb'),format='kmb')
    (dest/'build.json').write_text(json.dumps(dict(sha=hashlib.sha256((dest/'invsqrt.kmb').read_bytes()).hexdigest(),source=hashlib.sha256(parent.with_suffix('.kmb').read_bytes()).hexdigest(),start=lo+1,end=hi,paid=5,hmrs=4,new_lines=len(prog),axes=axes,circuit=prog),indent=1));return dest
if __name__=='__main__':print(build(H/'joint_high_early/invsqrt.kmx','sqrt_two_joint'))
