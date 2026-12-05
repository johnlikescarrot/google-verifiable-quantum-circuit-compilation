"""Literal, workspace-checked all-chart post-prefix normalizer reference.

The native prefix is retained verbatim. This first independent composition
uses conservative 66-T streamed inverses and 90-T affine inverse characters.
It is a proof/debug reference; its measured cost decides whether it is useful.
No native source, saved candidate, or proof input is modified.
"""
import collections
import contextlib
import datetime
import hashlib
import json
import sys
from pathlib import Path

from low_workspace_inverse import FixedBuilder, ar, zero_flag
from exp.noscratch.kernels import mul_xor_noscratch, inverse3_noscratch
from exp.noscratch.schedules import norm_xor_noscratch
from exp.noscratch.phase39 import phase_inverse39
from lowwidth import classical_transpose
import norm_cache

W = Path('out/work/reverse_arch/current_groups')

class Builder(FixedBuilder):
    def __init__(self, clean, optimized=False, leaves=False):
        self.lines = []
        self.available = list(clean)
        self.live = {f'q{i}' for i in range(892)} - set(clean)
        self.peak = len(self.live)
        self.nbits = 101418
        self.milestones = []
        self.optimized = optimized
        self.leaves = leaves
        self.unit_records = []

    def emit(self, op, args, control=None):
        seq = [a if isinstance(a, (list, tuple)) else [a] for a in args]
        n = max(map(len, seq), default=1)
        assert all(len(a) in (1, n) for a in seq)
        for j in range(n):
            row = [str(a[0 if len(a) == 1 else j]) for a in seq]
            guards = [str(control)] if control is not None else []
            if op in ('Z', 'CZ', 'CCZ', 'NEG'):
                guards = [a for a in row if a.startswith('b')] + guards
                row = [a for a in row if a.startswith('q')]
                opj = ['NEG', 'Z', 'CZ', 'CCZ'][len(row)]
            elif op in ('CX', 'CCX') and row[-1].startswith('q'):
                guards = [a for a in row[:-1] if a.startswith('b')] + guards
                row = [a for a in row[:-1] if a.startswith('q')] + row[-1:]
                opj = ['X', 'CX', 'CCX'][len(row) - 1]
            elif op == 'CX' and row[-1].startswith('b'):
                assert row[0].startswith('b'), ('quantum to classical CX', row)
                guards = row[:1] + guards
                row = row[-1:]
                opj = 'BIT_INVERT'
            else:
                opj = op
            for c in guards[:-1]:
                self.lines.append('PUSH_CONDITION if ' + c)
            self.lines.append(opj + (' ' + ' '.join(row) if row else '') +
                              (' if ' + guards[-1] if guards else ''))
            for _ in guards[:-1]:
                self.lines.append('POP_CONDITION')

    def bit_store(self, x, value, control=None):
        self.emit('BIT_STORE1' if value else 'BIT_STORE0', [x], control)

    def push_condition(self, c):
        self.lines.append('PUSH_CONDITION if ' + str(c))

    def pop_condition(self):
        self.lines.append('POP_CONDITION')

    def checkpoint(self, name):
        c = collections.Counter(s.split()[0] for s in self.lines)
        self.milestones.append(dict(name=name, lines=len(self.lines),
                                    T=sum(c[x] for x in ('CCX','CCZ','CSWAP')),
                                    clean=list(self.available), live=892-len(self.available)))

def stream_inverse(b, x, saved=None, retain=0):
    """Inv0 in place, 3/21/66 T and n clean; returns original-x mask.

    Every internal inverse mask is closed while its norm source is live.
    No width-adaptive import, hidden allocation, or initialized-output alias.
    """
    n = len(x)
    if n == 6 and b.leaves:
        from normalizer_leaves import LEAVES
        space = len(b.available)
        name = 'nonzero16' if space >= 10 else 'nonzero19' if space >= 7 else 'generic20'
        assert space >= 6
        return LEAVES[name](b,x)
    if n == 3:
        y = inverse3_noscratch(b, x)
        mask = b.alloc_bits(3)
        b.hmr(x, mask); b.swap(x, y); b.free(y)
        return mask
    k = n // 2
    to, back, K = ar.tower(n)
    ar.linear_inplace(b, x, to)
    if saved:
        assert n == 12
        N = norm_cache.rebuild(b, x, saved, K)
    else:
        N = b.alloc_qubits(k)
        norm_xor_noscratch(b, x, N, K)
    nm = stream_inverse(b, N)
    ar._phase_norm(b, x, nm, K); b.free(nm)
    out = b.alloc_qubits(k)
    mul_xor_noscratch(b, x[k:], N, out)
    mask = b.alloc_bits(n)
    b.hmr(x[k:], mask[k:])
    mul_xor_noscratch(b, x[:k], N, x[k:])
    b.cx(out, x[k:]); b.hmr(x[:k], mask[:k])
    b.swap(x[:k], x[k:]); b.swap(x[k:], out); b.free(out)
    held = None
    if retain:
        assert n == 12
        columns, backnorm = norm_cache.layout(retain)
        ar.linear_inplace(b, N, columns)
        mm = b.alloc_bits(6); b.bit_store(mm, False)
        b.hmr(N[retain:], mm[retain:]); b.free(N[retain:])
        original = classical_transpose(b, mm, columns); b.free(mm)
        ar._phase_norm(b, x, original, K); b.free(original)
        held = N[:retain]
    else:
        ar._erase_norm(b, x, N, K); b.free(N)
    ar.linear_inplace(b, x, back)
    result = classical_transpose(b, mask, to); b.free(mask)
    return (result, held) if retain else result

def scale_defer(b, x, y):
    out = b.alloc_qubits(12)
    mul_xor_noscratch(b, x, y, out)
    mask = b.alloc_bits(12)
    b.hmr(x, mask); b.swap(x, out); b.free(out)
    return mask

def inverse_phase6(b, x, mask):
    to, back, K = ar.tower(6)
    ar.linear_inplace(b, x, to)
    mt = classical_transpose(b, mask, back)
    N = b.alloc_qubits(3); norm_xor_noscratch(b, x, N, K)
    inv = inverse3_noscratch(b, N)
    b.cx(x[3:], x[:3])
    ar.phase_product(b, x[:3], inv, mt[:3])
    ar.phase_product(b, x[3:], inv, mt[3:])
    b.cx(x[3:], x[:3])
    ar.erase_inverse(b, N, inv); b.free(inv)
    ar._erase_norm(b, x, N, K); b.free(N)
    ar.linear_inplace(b, x, back); b.free(mt)

def inverse_character(b, g, constant, terms, saved_input=None):
    """constant.inv(g) + sum mask.(term*inv(g)); 90 T, <=12 clean.

    A fresh parity wire implements each quantum coefficient without
    classical first-nonzero branching. All-zero g maps inv(g) to zero.
    """
    to, back, K = ar.tower(12)
    ar.linear_inplace(b, g, to)
    if saved_input:
        N = norm_cache.rebuild(b, g, saved_input, K)
    else:
        N = b.alloc_qubits(6); norm_xor_noscratch(b, g, N, K)
    retained = []
    if b.optimized:
        count = min(6, max(0, len(b.available)-6))
        retained = b.alloc_qubits(count)
        columns, _ = norm_cache.layout(count)
        ar.linear_xor(b, N, retained, [v & ((1<<count)-1) for v in columns])
    nm = stream_inverse(b, N)
    ar._phase_norm(b, g, nm, K); b.free(nm)
    b.cx(g[6:], g[:6])
    F = ar.field(12)
    anc = b.alloc_qubits(1)[0]
    for seg in (0, 1):
        x = g[6*seg:6*seg+6]
        for sm, value in ar.tensor(6):
            h = ar.apply(back, value << (6*seg))
            offset = b.alloc_bits(1)[0]; b.bit_store(offset, False)
            for j in ar.bits(h): b.cx(constant[j], offset)
            co = []
            for xx, mm in terms:
                for i in range(12):
                    controls = [mm[j] for j in ar.bits(F.mul(1 << i, h))]
                    for bit in controls: b.emit('CX', [xx[i], anc], bit)
                    co.append((xx[i], controls))
            ix = list(ar.bits(sm)); p = ix[0]
            for i in ix[1:]: b.cx(x[i],x[p]); b.cx(N[i],N[p])
            b.emit('CZ', [x[p],N[p]], offset)
            b.ccz(x[p], N[p], anc)
            for i in reversed(ix[1:]): b.cx(N[i],N[p]); b.cx(x[i],x[p])
            for q, controls in reversed(co):
                for bit in reversed(controls): b.emit('CX', [q,anc], bit)
            b.free(offset)
    b.free(anc); b.cx(g[6:], g[:6])
    im = b.alloc_bits(6); b.hmr(N, im); b.free(N)
    if b.optimized:
        N = norm_cache.rebuild(b, g, retained, K)
    else:
        N = b.alloc_qubits(6); norm_xor_noscratch(b, g, N, K)
    inverse_phase6(b, N, im); b.free(im)
    ar._erase_norm(b, g, N, K); b.free(N)
    ar.linear_inplace(b, g, back)

def inverse_phase36_13(b, x, mask):
    """The 39-T direct routine with its erased norm bit kept: 36 T /13 clean."""
    to, back, K = ar.tower(12); ar.linear_inplace(b,x,to)
    mt=classical_transpose(b,mask,back)
    D=b.alloc_qubits(6); norm_xor_noscratch(b,x,D,K)
    to6,back6,K6=ar.tower(6); ar.linear_inplace(b,D,to6)
    E=b.alloc_qubits(3); norm_xor_noscratch(b,D,E,K6)
    w=inverse3_noscratch(b,E)
    anc=b.alloc_qubits(1)[0]; F=ar.field(6)
    def coefficient(h):
        for j in range(6):
            for k in ar.bits(F.mul(h,1<<j)):
                b.emit('CX',[x[j],anc],mt[k])
                b.emit('CX',[x[j+6],anc],mt[k])
                b.emit('CX',[x[j+6],anc],mt[k+6])
    for segment in (0,1):
        if not segment: b.cx(D[3:],D[:3])
        a=D[3*segment:3*segment+3]
        for m,v in ar.tensor(3):
            h=ar.apply(back6,v<<(3*segment)); ix=list(ar.bits(m)); p=ix[0]
            coefficient(h)
            for j in ix[1:]: b.cx(a[j],a[p]); b.cx(w[j],w[p])
            b.ccz(a[p],w[p],anc)
            for j in reversed(ix[1:]): b.cx(w[j],w[p]); b.cx(a[j],a[p])
            coefficient(h)
        if not segment: b.cx(D[3:],D[:3])
    b.free(anc); ar.erase_inverse(b,E,w); b.free(w)
    ar._erase_norm(b,D,E,K6); b.free(E); ar.linear_inplace(b,D,back6)
    ar._erase_norm(b,x,D,K); b.free(D); ar.linear_inplace(b,x,back); b.free(mt)

def chart(b, r, flag, reverse=False):
    """r -> r^2+r+2048+(2048+1)*flag, preserving a kernel bit in flag."""
    F = ar.field(12)
    cols = tuple((F.square(1<<j)^(1<<j)) | ((j==0)<<12) for j in range(12)) + (2049,)
    if reverse:
        b.gf2_iadd(2048, target=r)
        ar.linear_inplace(b, list(r)+[flag], ar.inverse_columns(cols))
    else:
        ar.linear_inplace(b, list(r)+[flag], cols)
        b.gf2_iadd(2048, target=r)

def scalar_zero_phase(b, x, mask):
    b.x(x)
    nodes = b.alloc_qubits(len(x)-2)
    b.init_and(x[0], x[1], nodes[0])
    for j in range(1,len(nodes)): b.init_and(nodes[j-1], x[j+1], nodes[j])
    b.emit('CZ', [nodes[-1], x[-1]], mask)
    for j in reversed(range(len(nodes))):
        if j: b.del_and(nodes[j-1], x[j+1], nodes[j])
        else: b.del_and(x[0], x[1], nodes[0])
    b.free(nodes); b.x(x)

# Capture actual emitted call intervals and interfaces so a separate tool can
# prove literal wire-renaming equivalence to the exhaustively proved units.
_stream_inverse_implementation = stream_inverse
def stream_inverse(b, x, saved=None, retain=0):
    if len(x)!=12:
        return _stream_inverse_implementation(b,x,saved,retain)
    record=dict(kind='stream',start=len(b.lines),source=list(x),saved=list(saved or []),
                retain=retain,clean=list(b.available),classical_start=b.nbits)
    result=_stream_inverse_implementation(b,x,saved,retain)
    record.update(end=len(b.lines),returned=result[0] if retain else result,
                  held=result[1] if retain else [])
    b.unit_records.append(record)
    return result

_inverse_character_implementation = inverse_character
def inverse_character(b,g,constant,terms,saved_input=None):
    record=dict(kind='character',start=len(b.lines),source=list(g),saved=list(saved_input or []),
                constant=list(constant),terms=[(list(x),list(m)) for x,m in terms],
                clean=list(b.available),classical_start=b.nbits)
    _inverse_character_implementation(b,g,constant,terms,saved_input)
    record.update(end=len(b.lines));b.unit_records.append(record)

_inverse_phase_implementation = inverse_phase36_13
def inverse_phase36_13(b,g,mask):
    record=dict(kind='inverse_phase',start=len(b.lines),source=list(g),saved=[],
                constant=list(mask),terms=[],clean=list(b.available),classical_start=b.nbits)
    _inverse_phase_implementation(b,g,mask)
    record.update(end=len(b.lines));b.unit_records.append(record)

def postprefix(b, frame):
    q = lambda ids:[f'q{i}' for i in ids]
    R=q(frame['input_R']['q']); D=q(frame['input_U']['q'])
    A=q(frame['input_A']); B=q(frame['input_B']); H=q(frame['head0'])
    flag=f"q{frame['high_zero_selector']}"
    r,g=D[:12],D[12:]; c=A[:12]; raw0=A[12:]; raw1=R[12:]
    lo=[f'b{i}' for i in frame['outgoing_low_b']]
    hi=[f'b{i}' for i in frame['outgoing_high_b']]
    if b.optimized:
        first,saved=stream_inverse(b,g,retain=2)
    else:
        first=stream_inverse(b,g); saved=None
    rm=scale_defer(b,r,g)
    mul_xor_noscratch(b,r,raw1,raw0)
    m1=scale_defer(b,raw1,g)
    mul_xor_noscratch(b,r,B[12:],B[:12])
    mb1=scale_defer(b,B[12:],g)
    reciprocal=stream_inverse(b,g,saved=saved)
    b.cz(g,first); ar.phase_product(b,r,g,rm)
    ar.phase_product(b,raw1,g,m1); ar.phase_product(b,B[12:],g,mb1)
    b.free(first+rm+m1+mb1)
    b.checkpoint('ratio_and_high_payloads')
    chart(b,r,flag); gm=scale_defer(b,g,r); chart(b,r,flag,True)
    if b.optimized:
        hm,saved=stream_inverse(b,g,retain=2)
    else:
        hm=stream_inverse(b,g); saved=None
    mc=scale_defer(b,c,g); mr0=scale_defer(b,raw0,g); mb0=scale_defer(b,B[:12],g)
    inverse_character(b,g,hm,[(c,mc),(raw0,mr0),(B[:12],mb0)],saved_input=saved)
    b.free(hm+mc+mr0+mb0)
    b.checkpoint('all_low_payloads_and_their_characters')
    b.x(r[0]); b.cx(flag,r[0])
    ar.phase_product(b,r,c,lo)
    b.cx(H[12:],c); b.hmr(c,hi)
    # Actual R was held across the numerator measurements in A.high/R.high.
    mul_xor_noscratch(b,r,raw0,raw1)
    mul_xor_noscratch(b,r,B[:12],B[12:]); b.swap(B[:12],B[12:])
    b.swap(c,raw1) # A=[result.low,result.high], R.high=0.
    b.free(raw1)
    b.x(r[0]); b.cx(flag,r[0])
    chart(b,r,flag)
    v=b.alloc_qubits(12); mul_xor_noscratch(b,g,r,v)
    b.cz(v,reciprocal)
    (inverse_phase36_13 if b.optimized else phase_inverse39)(b,v,gm)
    vm=b.alloc_bits(12); b.hmr(v,vm); b.free(v)
    ar.phase_product(b,g,r,vm); b.free(vm+reciprocal+gm)
    chart(b,r,flag,True)
    b.checkpoint('payloads_complete_and_first_source_characters_closed')
    # Old zero chart additionally has one private constant character.
    if not b.leaves:
        z=zero_flag(b,g); zm=b.alloc_bits(1)[0]; b.hmr(z,zm); b.free(z)
    b.x(r[0]); b.cx(flag,r[0]); mask=scale_defer(b,r,g)
    zero=b.alloc_bits(12); b.bit_store(zero,False)
    inverse_character(b,g,zero,[(r,mask)]); b.free(zero+mask)
    b.cswap(flag,r,g)
    for a,m in zip(D,frame['incoming_gauge_b']): b.emit('Z',[a],f'b{m}')
    fm=b.alloc_bits(1)[0]; b.hmr(flag,fm); b.free(flag)
    scalar_zero_phase(b,g,fm)
    # B is the square of the field product plus H.high in its low half.
    from search_continuant_liveness import emul
    ar.linear_inplace(b,B,[emul(1<<i,1<<i) for i in range(24)])
    b.cx(H[12:],B[:12])
    b.checkpoint('closed_postprefix')

def main():
    gid=int(sys.argv[1]) if len(sys.argv)>1 else 2
    frame=json.loads((W/f'g{gid:02d}/interface.json').read_text())
    prefix=json.loads((W/f'g{gid:02d}/prefix_universal_proof.json').read_text())
    end=prefix['end']; source=(W/f'g{gid:02d}/core.kmx').read_text().splitlines()
    keep=source[:end-frame['core_start']]
    clean=frame['input_R']['q'][:12]+[x for x in frame['input_clean'] if x!=frame['high_zero_selector']]
    leaves='--leaves' in sys.argv
    optimized='--optimized' in sys.argv or leaves
    b=Builder([f'q{i}' for i in clean],optimized,leaves); postprefix(b,frame)
    raw='\n'.join(keep+b.lines)+'\n'
    version='postprefix_reference_v3' if leaves else 'postprefix_reference_v2' if optimized else 'postprefix_reference'
    dest=W/f'g{gid:02d}'/version; dest.mkdir(exist_ok=True)
    (dest/'core.kmx').write_text(raw); (dest/'postprefix.kmx').write_text('\n'.join(b.lines)+'\n')
    counts=collections.Counter(s.split()[0] for s in b.lines)
    row=dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),group_id=gid,
             status='EMITTED_NOT_YET_PROVED',native_core_T=frame['core_T'],native_postprefix_T=frame['core_T']-prefix['T'],
             new_postprefix_T=sum(counts[o] for o in ['CCX','CCZ','CSWAP']),prefix_T=prefix['T'],
             core_sha256=hashlib.sha256(raw.encode()).hexdigest(),clean_initial=clean,
             clean_at_return=b.available,peak_Q=b.peak,private_classical_end=b.nbits,
             milestones=b.milestones,ops=counts,
             unit_records=b.unit_records,
             note='Independent conservative reference, not an improved candidate. No saved KMB modified.')
    (dest/'manifest.json').write_text(json.dumps(row,indent=2)+'\n')
    print(json.dumps({k:row[k] for k in ['status','group_id','native_postprefix_T','new_postprefix_T','peak_Q']}))

if __name__=='__main__': main()
