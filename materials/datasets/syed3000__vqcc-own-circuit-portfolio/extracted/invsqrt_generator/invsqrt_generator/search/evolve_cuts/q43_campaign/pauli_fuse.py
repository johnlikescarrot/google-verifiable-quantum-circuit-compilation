"""Fuse remote Toffolis by transporting their two controls and Pauli action through native gates."""
from collections import defaultdict
from dataclasses import dataclass, replace
import hashlib
import json
from pathlib import Path
import sys

import kickmix as km


HERE = Path(__file__).resolve().parent


@dataclass(frozen=True)
class Gate:
    name: str
    q: tuple
    guard: frozenset
    suffix: str


@dataclass(frozen=True)
class Update:
    a: int
    b: int
    x: int
    z: int
    ac: int = 0
    bc: int = 0
    neg: int = 0


def parsed(lines):
    result = []
    scopes = [frozenset()]
    versions = defaultdict(int)
    for i, line in enumerate(lines):
        fields = line.split()
        name = fields[0] if fields else '#'
        suffix = ''
        guard = scopes[-1]
        if len(fields) > 2 and fields[-2] == 'if':
            flag = fields[-1]
            guard = guard | {(flag, versions[flag])}
            suffix = ' if ' + flag
            fields = fields[:-2]
        pins = tuple(int(t[1:]) for t in fields[1:] if t.startswith('q') and t[1:].isdigit())
        if name == 'PUSH_CONDITION':
            scopes.append(guard)
        elif name == 'POP_CONDITION':
            scopes.pop()
        elif name == 'HMR' or name.startswith('BIT_'):
            versions[fields[-1]] = i + 1
        result.append(Gate(name, pins, guard, suffix))
    assert len(scopes) == 1
    return result


def directions(g):
    if g.name == 'CCX':
        a, b, t = (1 << p for p in g.q)
        yield Update(a, b, t, 0)
    elif g.name == 'CCZ':
        for j in range(3):
            a, b, t = (1 << g.q[(j+k) % 3] for k in range(3))
            yield Update(a, b, 0, t)


def conjugate(u, gate):
    """Return the same controlled real Pauli after the gate, or stop before higher-degree interactions."""
    a, b, x, z, ac, bc, neg = u.a, u.b, u.x, u.z, u.ac, u.bc, u.neg
    op = gate.name
    q = tuple(1 << p for p in gate.q)
    if op in ('X', 'Z'):
        e = q[0]
        if op == 'X':
            ac ^= bool(a & e)
            bc ^= bool(b & e)
            neg ^= bool(z & e)
        else:
            neg ^= bool(x & e)
    elif op == 'CX':
        c, t = q
        if a & t: a ^= c
        if b & t: b ^= c
        if x & c: x ^= t
        if z & t: z ^= c
    elif op == 'CZ':
        c, t = q
        neg ^= bool(x & c) and bool(x & t)
        if x & c: z ^= t
        if x & t: z ^= c
    elif op == 'SWAP':
        c, t = q
        def swap(v):
            return v ^ (c|t) if bool(v&c) != bool(v&t) else v
        a, b, x, z = map(swap, (a, b, x, z))
    elif op == 'CCX':
        c, d, t = q
        if ((a|b|z) & t) or (x & (c|d)):
            return None
    elif op == 'CCZ':
        if x & sum(q): return None
    elif op == 'Z_POW':
        if x & q[0]: return None
    elif op == 'HMR':
        if (a|b|x|z) & q[0]: return None
    elif op == 'CSWAP':
        raise AssertionError('expand controlled swaps before scanning')
    elif op not in ('#','REGISTER','APPEND_TO_REGISTER','PUSH_CONDITION','POP_CONDITION','NEG') and not op.startswith('BIT_'):
        raise ValueError(op)
    else:
        return u
    return Update(a, b, x, z, int(ac), int(bc), int(neg))


def expansion(lines):
    base = []
    for line in lines:
        w = line.split()
        if w and w[0] == 'CSWAP':
            c, p, t = w[1:4]
            suffix = ' ' + ' '.join(w[4:]) if len(w) > 4 else ''
            # The two CNOTs expose the parity input to a single ordinary Toffoli.
            base.extend(s + suffix for s in (f'CX {t} {p}', f'CCX {c} {p} {t}', f'CX {t} {p}'))
        else:
            base.append(line)
    return base


def pin(e):
    assert e and not e & (e-1)
    return 'q' + str(e.bit_length()-1)


def ones(mask):
    while mask:
        e = mask & -mask
        yield e
        mask ^= e


def parity_pair(a, b, op, target=None):
    assert a and b and a != b
    p = a & -a
    frame = [f'CX {pin(i)} {pin(p)}' for i in ones(a ^ p)]
    current = b ^ ((a ^ p) if b & p else 0)
    available = current & ~p
    t = available & -available
    assert t
    frame.extend(f'CX {pin(i)} {pin(t)}' for i in ones(current ^ t))
    suffix = ' ' + pin(target) if target else ''
    return frame + [f'{op} {pin(p)} {pin(t)}'+suffix] + frame[::-1]


def fused(early, late):
    if (early.x, early.z) != (late.x, late.z): return None
    dst = late.x | late.z
    if dst & (early.a | early.b | late.a | late.b): return None
    common = {early.a,early.b,early.a^early.b} & {late.a,late.b,late.a^late.b}
    if not common: return None
    g = min(common, key=int.bit_count)

    def decompose(u):
        h = u.b if u.a == g else u.a
        assert h != g
        ag, ah = int(u.a != h), int(u.a != g)
        bg, bh = int(u.b != h), int(u.b != g)
        assert (ag * bh) ^ (ah * bg)
        linear = (g if ag * bg else 0) ^ (h if ah * bh else 0)
        linear ^= (u.a if u.bc else 0) ^ (u.b if u.ac else 0)
        return h, linear, u.ac * u.bc

    h1, l1, c1 = decompose(early)
    h2, l2, c2 = decompose(late)
    h, linear, const = h1 ^ h2, l1 ^ l2, c1 ^ c2
    out = []
    if early.neg:
        out += parity_pair(early.a, early.b, 'CZ')
        for m in ((early.a if early.bc else 0) ^ (early.b if early.ac else 0),):
            out.extend('Z '+pin(i) for i in ones(m))
        if early.ac * early.bc: out.append('NEG')
    if h == g:
        linear ^= g
        h = 0
    if h: out += parity_pair(g, h, 'CCX' if late.x else 'CCZ', dst)
    for e in ones(linear): out.append(('CX ' if late.x else 'CZ ') + pin(e) + ' ' + pin(dst))
    if const: out.append(('X ' if late.x else 'Z ') + pin(dst))
    return out, 2-int(bool(h))


def scan(lines):
    ops = parsed(lines)
    choices = []
    for i, gate in enumerate(ops):
        for u in directions(gate):
            for j in range(i+1, len(ops)):
                g = ops[j]
                if gate.guard == g.guard:
                    for v in directions(g):
                        match = fused(u, v)
                        if match:
                            repl, saved = match
                            choices.append((i, j, saved, len(gate.guard), [s + g.suffix for s in repl]))
                new = conjugate(u, g)
                if new is None or (new != u and not g.guard.issubset(gate.guard)): break
                u = new
    return choices


def evolve(src, outdir):
    parent = src.read_text().splitlines()
    rows = expansion(parent)
    trace = []
    for step in range(12):
        opts = scan(rows)
        if not opts: break
        # Disjoint propagation intervals guarantee that later selected transports stay valid.
        final = {}
        for item in sorted(opts,key=lambda z:(-(z[2]/(2**z[3])),z[1]-z[0],len(z[4]))):
            i,j,saved,guards,repl=item
            if any(i <= b and a <= j for a,b in final):continue
            final[i,j]=(repl,saved,guards)
        replace_at={}
        records=[]
        for (i,j),(repl,saved,guards) in sorted(final.items()):
            replace_at[i]=[];replace_at[j]=repl
            records.append(dict(start=i+1,finish=j+1,static_saving=saved,guard_size=guards))
        trace.append(dict(options=len(opts),changes=records))
        print('generation',step,'choices',len(opts),'selected',len(records),'static',sum(r['static_saving'] for r in records),flush=True)
        rows=[op for i,line in enumerate(rows) for op in replace_at.get(i,[line])]
    outdir.mkdir(exist_ok=True)
    rec=dict(parent=hashlib.sha256(src.with_suffix('.kmb').read_bytes()).hexdigest(),generations=trace)
    if trace:
        text='\n'.join(rows)+'\n'; (outdir/'invsqrt.kmx').write_text(text)
        c=km.Circuit(text);c.to_file(str(outdir/'invsqrt.kmb'),format='kmb')
        rec.update(width=c.num_qubits,sha256=hashlib.sha256((outdir/'invsqrt.kmb').read_bytes()).hexdigest())
    (outdir/'build.json').write_text(json.dumps(rec,indent=2)+'\n')
    print('generations',len(trace),flush=True)


if __name__=='__main__':
    evolve(Path(sys.argv[1]),HERE/sys.argv[2])
