"""Synthesize the public lookup with one fewer wire using exact truth tables.

All measurements erase functions represented exactly as degree-two polynomials
of the surviving wires; their conditioned Z/CZ repairs cost no Toffoli. This is
a module experiment, not a complete submission. No angle or table changes.
"""
from pathlib import Path
import os
import argparse, json, time, itertools, random

W = Path('/workspaces/dfthc_work/sol_inv2')
M = (1 << 256) - 1


class GF:
    def __init__(self, columns=()):
        self.rows = {}
        for j, v in enumerate(columns):
            self.add(v, 1 << j)

    def add(self, v, mask):
        while v:
            p = v.bit_length() - 1
            if p not in self.rows:
                self.rows[p] = (v, mask)
                return None
            r, s = self.rows[p]
            v ^= r
            mask ^= s
        return mask

    def reduce(self, v):
        mask = 0
        while v:
            p = v.bit_length() - 1
            if p not in self.rows:
                return v, mask
            r, s = self.rows[p]
            v ^= r
            mask ^= s
        return 0, mask

    def solve(self, v):
        r, m = self.reduce(v)
        return None if r else m


def parity(x):
    return x.bit_count() & 1


def basis_gate(q, line):
    p = line.split()
    op = p[0]
    ids = [int(v[1:]) for v in p[1:] if v.startswith('q') and v[1:].isdigit()]
    if op == 'X': q[ids[0]] ^= M
    elif op == 'CX': q[ids[1]] ^= q[ids[0]]
    elif op == 'CCX': q[ids[2]] ^= q[ids[0]] & q[ids[1]]
    elif op == 'SWAP': q[ids[0]], q[ids[1]] = q[ids[1]], q[ids[0]]
    elif op in ('R', 'HMR'):
        for j in ids: q[j] = 0
    return op, ids


class Compiler:
    def __init__(self, seed, strategy='target', plan=None,omit=None):
        self.ls = (W / 'out/public.kmx').read_text().splitlines()
        self.wires = list(range(14, 23)) + list(range(24, 61))
        self.v = [0] * 46
        for i in range(8):
            self.v[self.wires.index(14 + i)] = sum(((a >> i) & 1) << a for a in range(256))
        self.out = []
        self.events = []
        self.measures = 0
        self.recomputes = 0
        self.skipped = 0
        self.rng = random.Random(seed)
        self.seed = seed
        self.strategy = strategy
        self.plan = {d['line']:int(d['actual_kernel'],16) for d in plan['reloads']} if plan else {}
        self.omit=omit
        self.encoded_kernel=int(plan['encoded_kernel'],16) if plan and plan.get('highphase') else None
        self.final_full_kernel=int(plan['final_full_kernel'],16) if plan and plan.get('highphase') else None
        self.t0 = time.time()

    def emit(self, op, *ids, cond=None):
        line = ' '.join([op] + [f'q{self.wires[i]}' for i in ids])
        if cond is not None: line += f' if b{cond}'
        self.out.append(line)
        if op == 'X': self.v[ids[0]] ^= M
        elif op == 'CX': self.v[ids[1]] ^= self.v[ids[0]]
        elif op == 'CCX': self.v[ids[2]] ^= self.v[ids[0]] & self.v[ids[1]]
        elif op == 'SWAP': self.v[ids[0]], self.v[ids[1]] = self.v[ids[1]], self.v[ids[0]]

    def h_basis(self):
        return GF([M] + self.v)

    def and_into(self, a, b, target):
        gf = GF([M] + [v if j != target else 0 for j, v in enumerate(self.v)])
        am, bm = gf.solve(a), gf.solve(b)
        assert am is not None and bm is not None
        assert not ((am | bm) >> (target + 1) & 1), (target, am, bm)
        if not a or not b: return
        if a == M or b == M or a == b or a == (b ^ M):
            value = a & b
            m = gf.solve(value)
            assert m is not None and not (m >> (target + 1) & 1)
            if m & 1: self.emit('X', target)
            for j in range(46):
                if m >> (j + 1) & 1: self.emit('CX', j, target)
            return
        aa = am >> 1
        pa = next(j for j in range(46) if aa >> j & 1)
        pre = [('CX', j, pa) for j in range(46) if j != pa and aa >> j & 1]
        # Coordinates of B after replacing wire pa by parity A.
        bb = bm >> 1
        if bb >> pa & 1: bb ^= aa ^ (1 << pa)
        pb = next(j for j in range(46) if j != pa and bb >> j & 1)
        pre += [('CX', j, pb) for j in range(46) if j != pb and bb >> j & 1]
        for op, *ids in pre: self.emit(op, *ids)
        assert self.v[pa] in (a, a ^ M)
        flips = []
        for j, want in [(pa, a), (pb, b)]:
            if self.v[j] != want:
                assert self.v[j] == (want ^ M)
                self.emit('X', j); flips.append(j)
        self.emit('CCX', pa, pb, target)
        for j in reversed(flips): self.emit('X', j)
        for op, *ids in reversed(pre): self.emit(op, *ids)

    def erase(self, target):
        """HMR plus exact quadratic phase repair, with no Toffoli gates."""
        value = self.v[target]
        if not value: return
        columns = [M]
        terms = [()]
        for j, v in enumerate(self.v):
            if j != target and v:
                columns.append(v); terms.append((j,))
        gf = GF(columns)
        mask = gf.solve(value)
        if mask is None:
            active = [j for j, v in enumerate(self.v) if j != target and v]
            for j, k in itertools.combinations(active, 2):
                index = len(terms)
                terms.append((j, k)); gf.add(self.v[j] & self.v[k], 1 << index)
                mask = gf.solve(value)
                if mask is not None: break
        if mask is None:
            raise RuntimeError(f'No quadratic erasure at {len(self.out)}, target {target}')
        bit = 90000 + self.measures
        self.measures += 1
        self.out.append(f'HMR q{self.wires[target]} b{bit}')
        self.v[target] = 0
        for j, term in enumerate(terms):
            if mask >> j & 1:
                self.emit(['NEG', 'Z', 'CZ'][len(term)], *term, cond=bit)

    def kernel(self, q, after_line, required):
        """Choose the absent direction to survive the longest future prefix."""
        sg = GF([M] + q)
        active = [i + 1 for i, v in enumerate(q) if v]
        assert len(sg.rows) == len(active) + 1
        equations = GF()
        equations.add(1, 0)
        for i in range(63):
            if i not in active and i != 0: equations.add(1 << i, 0)
        for val in required:
            mask = sg.solve(val)
            assert mask is not None
            equations.add(mask, 0)
        def choose():
            free = [i for i in active if i not in equations.rows]
            if not free: return None
            z = 1 << self.rng.choice(free)
            for p, (row, _) in sorted(equations.rows.items()):
                if parity(row & z): z ^= 1 << p
            return z
        k = choose()
        assert k is not None
        dirs = [1 << (i + 1) for i in range(62)]
        last = after_line
        for n in range(after_line, 15270):
            p = self.ls[n].split(); op = p[0]
            ids = [int(v[1:]) for v in p[1:] if v.startswith('q') and v[1:].isdigit()]
            needs = []
            if op == 'CX': a, b = ids; dirs[b] ^= dirs[a]
            elif op == 'SWAP': a, b = ids; dirs[a], dirs[b] = dirs[b], dirs[a]
            elif op == 'CCX': needs = [dirs[ids[0]], dirs[ids[1]]]
            elif op in ('HMR', 'R'):
                for j in ids: dirs[j] = 0
            # HMR phase repairs are replaced by our own exact erasures.
            if n == 15269:
                needs += [dirs[j] for j in [*range(14, 22), 22, 24, *range(29, 62)]]
            for row in needs:
                trial = GF(); trial.rows = equations.rows.copy(); trial.add(row, 0)
                if len(trial.rows) >= 63:
                    return k, last
                equations = trial
                if parity(row & k):
                    k = choose()
                    assert k is not None
            if needs: last = n + 1
        return k, last

    def replace(self, q, after_line, f, factors, kind):
        """Erase one basis direction and rematerialize a quadratic function."""
        sg = GF([M] + q)
        k, until = self.kernel(q, after_line, [f] + [v for pair in factors for v in pair])
        masks = [sg.solve(v) for v in self.v]
        assert all(m is not None for m in masks)
        choices = [j for j, m in enumerate(masks) if parity(m & k)]
        assert choices
        target = self.rng.choice(choices)
        for j in choices:
            if j != target: self.emit('CX', target, j)
        self.erase(target)
        for a, b in factors: self.and_into(a, b, target)
        assert self.v[target] == f
        self.events.append(dict(line=after_line, kind=kind, lookahead_through=until,
                                erasure_wire=self.wires[target], factors=len(factors), instructions=len(self.out)))

    def find_product(self, q, node):
        """Find A,B in H with A*B in S but outside H: one-gate reload."""
        sg, hg = GF([M] + q), self.h_basis()
        vals = [M] + self.v
        candidates = []
        # Current logical control forms often retain a short defining relation.
        for v in q:
            if v not in (0, M) and hg.solve(v) is not None: candidates.append(v)
        candidates += [v for v in self.v if v]
        candidates += [self.v[j] ^ self.v[k] for j, k in itertools.combinations(range(46), 2)]
        seen = set()
        for a in candidates:
            a = min(a, a ^ M)
            if not a or a in seen: continue
            seen.add(a)
            linear_map = GF()
            for j, v in enumerate(vals):
                residue = sg.reduce(a & v)[0]
                relation = linear_map.add(residue, 1 << j)
                if relation is None: continue
                b = 0
                for i, w in enumerate(vals):
                    if relation >> i & 1: b ^= w
                f = a & b
                if hg.solve(f) is None:
                    assert sg.solve(f) is not None
                    return f, [(a, b)], len(seen)
        # A linear solve for several fixed first factors gives an exact
        # quadratic reload; its gate price is retained even when uncompetitive.
        missing = next(v for v in q if hg.solve(v) is None)
        for attempt in range(16):
            firsts = []
            gf = self.h_basis()
            columns = [M] + self.v
            used = []
            for r in range(1, 9):
                if r <= 4 and attempt == 0:
                    a = self.v[(r * 11) % 46]
                else:
                    mask = self.rng.getrandbits(46)
                    a = 0
                    for j, v in enumerate(self.v):
                        if mask >> j & 1: a ^= v
                if not a: continue
                firsts.append(a)
                for j, v in enumerate(self.v):
                    index = len(columns); value = a & v
                    columns.append(value); used.append((len(firsts)-1, j))
                    gf.add(value, 1 << index)
                mask = gf.solve(missing)
                if mask is not None:
                    seconds = [0] * len(firsts)
                    for k, (i, j) in enumerate(used, 47):
                        if mask >> k & 1: seconds[i] ^= self.v[j]
                    factors = [(a, b) for a, b in zip(firsts, seconds) if a & b]
                    f = 0
                    for a, b in factors: f ^= a & b
                    assert sg.solve(f) is not None and hg.solve(f) is None
                    return f, factors, len(seen)
        raise RuntimeError(f'No quadratic reload at line {node}')

    def quadratic(self, value, excluded, attempts=4):
        """Fit value = linear + sum A_i*B_i over surviving basis functions."""
        vals = [v if j != excluded else 0 for j, v in enumerate(self.v)]
        best = None
        # Retain naturally factored reloads whenever the current code exposes one.
        one_factors = [v for v in vals if v]
        if hasattr(self,'current_q'):
            common=GF([M]+vals)
            one_factors += [v for v in self.current_q if v and common.solve(v) is not None]
        one_factors += [vals[j]^vals[k] for j,k in itertools.combinations(range(46),2) if vals[j] and vals[k]]
        seen=set()
        for a in one_factors:
            a=min(a,a^M)
            if not a or a in seen:continue
            seen.add(a);gf=GF([M]+vals)
            for j,v in enumerate(vals):gf.add(a&v,1<<(47+j))
            mask=gf.solve(value)
            if mask is not None:
                b=0
                for j,v in enumerate(vals):
                    if mask>>(47+j)&1:b^=v
                return ([(a,b)] if a&b else []),mask&((1<<47)-1)
        for attempt in range(attempts):
            gf = GF([M] + vals); columns = [M] + vals
            firsts = []; used = []
            for r in range(1, 9):
                if attempt == 0:
                    a = vals[(r * 11) % 46]
                else:
                    a = 0
                    mask = self.rng.getrandbits(46)
                    for j, v in enumerate(vals):
                        if mask >> j & 1: a ^= v
                if not a: continue
                firsts.append(a)
                for j, v in enumerate(vals):
                    k = len(columns); w = a & v
                    columns.append(w); used.append((len(firsts)-1, j))
                    gf.add(w, 1 << k)
                mask = gf.solve(value)
                if mask is None: continue
                seconds = [0] * len(firsts)
                for k, (i, j) in enumerate(used, 47):
                    if mask >> k & 1: seconds[i] ^= vals[j]
                factors = [(a, b) for a, b in zip(firsts, seconds) if a & b]
                linear = mask & ((1 << 47)-1)
                trial = (factors, linear)
                if best is None or len(factors) < len(best[0]): best = trial
                break
            if best is not None and len(best[0]) <= 4: break
        if best is None: raise RuntimeError('quadratic materialization failed')
        return best

    def move_missing(self, q, after_line, wanted, k=None):
        """Choose the absent word first, then synthesize the reload in survivors."""
        sg = GF([M] + q)
        if k is None: k, until = self.kernel(q, after_line, [wanted])
        else: until = after_line
        assert not parity(sg.solve(wanted) & k)
        masks = [sg.solve(v) for v in self.v]
        choices = [j for j, m in enumerate(masks) if parity(m & k)]
        target = self.rng.choice(choices)
        for j in choices:
            if j != target: self.emit('CX', target, j)
        self.current_q=q
        if os.environ.get('SOL2_SAVE_RELOADS'):
            save=W/'out/analysis/reload_problems';save.mkdir(exist_ok=True)
            fixture=dict(line=after_line+1,seed=self.seed,target=target,value=hex(wanted),
                         functions=[hex(v) if j!=target else '0x0' for j,v in enumerate(self.v)])
            (save/f'planned_s{self.seed}_line{after_line+1}.json').write_text(json.dumps(fixture,indent=2))
        factors, linear = self.quadratic(wanted, target)
        self.erase(target)
        for a, b in factors: self.and_into(a, b, target)
        if linear & 1: self.emit('X', target)
        for j in range(46):
            if linear >> (j+1) & 1: self.emit('CX', j, target)
        assert self.v[target] == wanted
        self.events.append(dict(line=after_line, kind='move_'+self.strategy,
                                lookahead_through=until, erasure_wire=self.wires[target],
                                factors=len(factors), instructions=len(self.out)))

    def finish(self, q, full_q):
        """Restore the 43 required lookup/address functions, then erase garbage."""
        omit=43 if self.encoded_kernel is not None else self.omit
        outs = [j for j in [*range(14, 22), 22, 24, *range(29, 62)] if j!=omit]
        destinations = [self.wires.index(j if j != 61 else (43 if omit==43 else 25)) for j in outs]
        wanted_values={j:q[j]^(q[43] if self.encoded_kernel is not None and self.encoded_kernel>>(j+1)&1 else 0) for j in outs}
        hg = self.h_basis()
        missing = next((wanted_values[j] for j in outs if hg.solve(wanted_values[j]) is None), None)
        if missing is not None:
            sg = GF([M] + full_q)
            if self.final_full_kernel is not None:k=self.final_full_kernel
            else:
                equations = GF([sg.solve(wanted_values[j]) for j in outs] + [1])
                for j, v in enumerate(full_q):
                    if not v: equations.add(1 << (j+1), 0)
                free = [i for i in range(63) if i not in equations.rows]
                assert free
                k = 1 << self.rng.choice(free)
                for p, (row, _) in sorted(equations.rows.items()):
                    if parity(row & k): k ^= 1 << p
            self.move_missing(full_q, 15270, missing, k)
            hg = self.h_basis()
        rows = [None] * 46
        desired = {}
        for logical, dest in zip(outs, destinations):
            mask = hg.solve(wanted_values[logical]); assert mask is not None, logical
            rows[dest] = mask >> 1
            desired[dest] = wanted_values[logical]
        independence = GF(v for v in rows if v is not None)
        for dest in range(46):
            if rows[dest] is None:
                for j in range(46):
                    v = 1 << j
                    if independence.solve(v) is None:
                        independence.add(v, 0); rows[dest] = v; break
        assert len(independence.rows) == 46
        # Row elimination reduces the desired matrix to I; reverse it to emit.
        matrix = rows.copy(); ops = []
        for col in range(46):
            pivot = next(i for i in range(col, 46) if matrix[i] >> col & 1)
            if pivot != col:
                matrix[col], matrix[pivot] = matrix[pivot], matrix[col]
                ops.append(('SWAP', col, pivot))
            for i in range(46):
                if i != col and matrix[i] >> col & 1:
                    matrix[i] ^= matrix[col]; ops.append(('CX', col, i))
        for op, *ids in reversed(ops): self.emit(op, *ids)
        for dest, value in desired.items():
            if self.v[dest] != value:
                assert self.v[dest] == value ^ M
                self.emit('X', dest)
        for dest in range(46):
            if dest not in desired: self.erase(dest)
        assert all(self.v[dest] == value for dest, value in desired.items())

    def run(self):
        q = [0] * 62
        for i in range(8): q[14+i] = sum(((a >> i) & 1) << a for a in range(256))
        count = 0
        for n in range(261, 14104):
            p = self.ls[n].split(); op = p[0]
            if op != 'CCX': basis_gate(q, self.ls[n]); continue
            aidx, bidx, t = [int(v[1:]) for v in p[1:]]
            a, b = q[aidx], q[bidx]; f = a & b
            hg = self.h_basis()
            if n+1 in self.plan:
                k=self.plan[n+1]
                candidates=[v for j,v in enumerate(q) if v and not(k>>(j+1)&1) and hg.solve(v) is None]
                if not candidates:
                    candidates=[q[j]^q[l] for j,l in itertools.combinations(range(62),2)
                                if not parity(k&((1<<(j+1))|(1<<(l+1)))) and hg.solve(q[j]^q[l]) is None]
                assert candidates
                self.move_missing(q,n,candidates[0],k);self.recomputes+=1;hg=self.h_basis()
                print('PLANNED_RELOAD',n+1,'factors',self.events[-1]['factors'],flush=True)
            if hg.solve(a) is None or hg.solve(b) is None:
                assert self.strategy!='planned',(n+1,'plan missed a control')
                wanted = a if hg.solve(a) is None else b
                if self.strategy == 'target':
                    self.move_missing(q, n, wanted, 1 << (t+1))
                elif self.strategy == 'lookahead':
                    self.move_missing(q, n, wanted)
                else:
                    rf, factors, tested = self.find_product(q, n + 1)
                    self.replace(q, n, rf, factors, 'reload')
                self.recomputes += 1
                print('RELOAD', n+1, 'factors', self.events[-1]['factors'], 'count', self.recomputes, flush=True)
                hg = self.h_basis()
                assert hg.solve(a) is not None and hg.solve(b) is not None
            before = GF([M] + q)
            qnew = q.copy(); qnew[t] ^= f
            after = GF([M] + qnew)
            if len(after.rows) > len(before.rows):
                clean = next((j for j, v in enumerate(self.v) if not v), None)
                if clean is not None: self.and_into(a, b, clean)
                else:
                    self.skipped += 1
                    self.events.append(dict(line=n+1, kind='skip_initial', target=t))
            else:
                coeff = [before.solve(v) for v in self.v]
                affected = [j for j, m in enumerate(coeff) if m >> (t + 1) & 1]
                if affected:
                    target = affected[0]
                    for j in affected[1:]: self.emit('CX', target, j)
                    self.and_into(a, b, target)
                    for j in affected[1:]: self.emit('CX', target, j)
                else: self.skipped += 1
            q = qnew
            assert all(after.solve(v) is not None for v in self.v)
            count += 1
        full_q = q.copy()
        for line in self.ls[14104:15270]: basis_gate(q, line)
        self.finish(q, full_q)
        return dict(seed=self.seed, evidence='partial-check', module='lookup 261..15270',omitted_output=self.omit,
                    encoded_kernel=hex(self.encoded_kernel) if self.encoded_kernel is not None else None,
                    strategy=self.strategy,
                    original_toffolis=count, synthesized_toffolis=sum(l.startswith('CCX ') for l in self.out),
                    reloads=self.recomputes, skipped=self.skipped, measurements=self.measures,
                    instructions=len(self.out), seconds=time.time()-self.t0, events=self.events)


def main():
    p = argparse.ArgumentParser(); p.add_argument('--seed', type=int, default=0)
    p.add_argument('--strategy', default='target', choices=['target','lookahead','product','planned'])
    p.add_argument('--plan',type=Path)
    p.add_argument('--omit-output',type=int)
    a = p.parse_args(); compiler = Compiler(a.seed, a.strategy,json.loads(a.plan.read_text()) if a.plan else None,a.omit_output)
    name = f'lookup61_{a.strategy}_seed{a.seed}'+(f'_omit{a.omit_output}' if a.omit_output is not None else '')+('_encoded' if compiler.encoded_kernel is not None else '')
    try:
        result = compiler.run()
    except Exception as e:
        result = dict(seed=a.seed, status='incomplete', error=repr(e),
                      reloads=compiler.recomputes, events=compiler.events,
                      seconds=time.time()-compiler.t0)
        (W/f'out/analysis/{name}.json').write_text(json.dumps(result,indent=2))
        raise
    (W/f'out/analysis/{name}.json').write_text(json.dumps(result,indent=2))
    (W/f'out/analysis/{name}.kmx').write_text('\n'.join(compiler.out)+'\n')
    print(json.dumps(result,indent=2),flush=True)


if __name__ == '__main__': main()
