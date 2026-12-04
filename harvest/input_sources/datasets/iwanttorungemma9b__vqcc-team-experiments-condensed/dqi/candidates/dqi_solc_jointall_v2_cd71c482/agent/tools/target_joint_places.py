"""Choose a field generator that supplies two shared GF16 places.

For u with t=Tr_24/12(u), n=Norm_24/12(u), the two-place
determinant at relative scale one is zero iff
    c^2*n*(n+t+1)=t^3.
Solve this equation over GF4096, then lift the norm/trace pair exactly.
"""
import json, sys
from pathlib import Path
sys.dont_write_bytecode = True
from joint_place_prepare import f12, K, emul, epow, apply, inverse_columns, prepare
from exp.arithmetic.field import _solve_output_vectors
from exp.mul99.kernels import tensor4

PAIR4 = ((1,7,140),(13,1,191),(12,8,45),(5,6,82),(4,3,17),(6,14,123),
         (11,9,55),(2,4,249),(7,5,234),(9,2,99),(8,12,182),(3,11,255))
f4 = __import__('kickmix').GF2Field(4)
def pull(mask, columns):
    return sum(((mask & v).bit_count() & 1) << j for j,v in enumerate(columns))
def nullspace(rows):
    basis = {}
    for x in rows:
        while x:
            p = x.bit_length()-1
            if p in basis: x ^= basis[p]
            else: basis[p] = x; break
    out = []
    for free in range(48):
        if free in basis: continue
        v = 1 << free
        for p,x in sorted(basis.items()):
            if (x & v).bit_count() & 1: v |= 1 << p
        out.append(v)
    return out
def find_frame(data, c):
    evs = data['evaluations']
    for scale in range(1,16):
        rows = []
        for index,s in [(0,1),(16,scale)]:
            ev = evs[index]
            # E(lambda*H)*s = E(sqrt(sigma*L(H)))^2.
            for i in range(24):
                lc = [f4.mul(s,apply(ev,emul(1<<j,1<<i))) for j in range(24)]
                hc = emul(c,1<<i) ^ ((1<<i)>>12)
                sc = [f4.square(apply(ev,epow(emul(1<<j,hc),1<<23))) for j in range(24)]
                for bit in range(4):
                    rows.append(sum(((v>>bit)&1)<<j for j,v in enumerate(lc))
                        | (sum(((v>>bit)&1)<<j for j,v in enumerate(sc))<<24))
        nb = nullspace(rows)
        if nb:
            v = next((v for v in nb if v&((1<<24)-1) and v>>24),None)
            if v is not None:
                return dict(c=c,lambda_head=v&((1<<24)-1),sigma=v>>24,
                            places=[0,16],scales=[1,scale],nullity=len(nb))
    raise AssertionError('Target generator did not yield its promised two places')
def construct(data, frame):
    selected = sorted(set(frame['places']) | set(range(10)))
    assert len(selected)==11
    evs = [data['evaluations'][i] for i in selected]
    low = tensor4()
    masks = [pull(m,ev) for ev in evs for m,w in low]
    eq = []
    for i in range(24):
        for j in range(i,24):
            eq.append((sum((((m>>i)&1)&((m>>j)&1))<<r for r,m in enumerate(masks)),emul(1<<i,1<<j)))
    outs = _solve_output_vectors(eq,99)
    assert all(outs)
    lam,sigma,c = frame['lambda_head'],frame['sigma'],frame['c']
    il,isz = epow(lam,(1<<24)-2),epow(sigma,(1<<24)-2)
    lcols = [emul(lam,1<<i) for i in range(24)]
    pcols = [epow(emul(sigma,emul(c,1<<i)^((1<<i)>>12)),1<<23) for i in range(24)]
    terms = []
    for j,(index,ev) in enumerate(zip(selected,evs)):
        out = _solve_output_vectors([(w,v) for (m,w),v in zip(low,outs[9*j:9*j+9])],4)
        xc = [apply(ev,z) for z in lcols]
        pc = [apply(ev,z) for z in pcols]
        if index in frame['places']:
            scale = frame['scales'][frame['places'].index(index)]
            assert [f4.square(v) for v in pc] == [f4.mul(scale,v) for v in xc]
            out1 = [emul(il,v) for v in out]
            out2 = [emul(isz,emul(v,v)) for v in [apply(out,f4.pow(1<<i,8)) for i in range(4)]]
            for a,b,w in PAIR4:
                terms.append((pull(a,xc),pull(b,ev),apply(out1,w&15)
                              | (apply(out2,f4.mul(scale,w>>4))<<24)))
        else:
            for m,w in low:
                v = apply(out,w)
                terms.append((pull(m,xc),pull(m,ev),emul(il,v)))
                terms.append((pull(m,pc),pull(m,ev),emul(isz,emul(v,v))<<24))
    combined = {}
    for a,b,w in terms: combined[a,b] = combined.get((a,b),0)^w
    terms = [(a,b,w) for (a,b),w in combined.items() if w]
    assert len(terms)<=186
    for i in range(24):
        for j in range(24):
            got = 0
            for a,b,w in terms:
                if (a>>i)&(b>>j)&1: got ^= w
            want = emul(1<<i,1<<j) | (emul(emul(c,1<<i)^((1<<i)>>12),emul(1<<j,1<<j))<<24)
            assert got==want,(c,i,j,got,want)
    return terms

if __name__ == '__main__':
    asroots = {f12.square(x)^x:x for x in range(4096)}
    eta = next(x for x in range(1,4096) if f12.pow(x,15)==1 and f12.pow(x,3)!=1 and f12.pow(x,5)!=1)
    sub = [f12.pow(eta,i) for i in range(4)]
    results = []
    for c in [289,305,519,737,803,1661,4058]:
        chosen = None
        for t in range(2,4096):
            # n^2+(t+1)n+t^3/c^2=0.
            rhs = f12.mul(f12.mul(f12.square(t),t),f12.invert(f12.square(f12.mul(c,t^1))))
            if rhs not in asroots: continue
            for y in (asroots[rhs],asroots[rhs]^1):
                n = f12.mul(t^1,y)
                arhs = f12.mul(n,f12.invert(f12.square(t))) ^ K
                if arhs not in asroots: continue
                a = f12.mul(t,asroots[arhs])
                theta = a | (t<<12)
                assert epow(theta,1<<12)^theta == t
                assert emul(theta,epow(theta,1<<12)) == n
                assert f12.mul(f12.square(c),f12.mul(n,n^t^1)) == f12.mul(f12.square(t),t)
                try:
                    inverse_columns([emul(v,epow(theta,j)) for j in range(6) for v in sub])
                except StopIteration: continue
                chosen = theta; break
            if chosen is not None: break
        assert chosen is not None
        prefix = f'out/work/target_places/c{c}'
        prepare(4,chosen,prefix)
        data = json.loads(Path(prefix+'.json').read_text())
        frame = find_frame(data,c)
        terms = construct(data,frame)
        result = dict(c=c,theta=chosen,frame=frame,terms=terms,rank=len(terms),basis_pairs=576,status='EXACT_PASS')
        Path(prefix+'_tensor.json').write_text(json.dumps(result,indent=2)+'\n')
        results.append({k:v for k,v in result.items() if k!='terms'})
        Path('out/work/target_places/summary.json').write_text(json.dumps(results,indent=2)+'\n')
        print('EXACT_PASS',c,'theta',chosen,'rank',len(terms),flush=True)
