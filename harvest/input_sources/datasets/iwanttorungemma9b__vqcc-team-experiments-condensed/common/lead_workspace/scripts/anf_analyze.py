"""Symbolically analyze an ANGLE_k circuit: track GF(2) polynomials (sets of monomials over selection bits)."""
import sys, collections
import kickmix as km
path = sys.argv[1]
c = km.Circuit.from_file(path, format='kmb' if path.endswith('kmb') else 'kmx')
regs = c.register_data
sel = [q.id for q in regs['selection']]
words = {name: [q.id for q in regs[name]] for name in regs if name.startswith('word_')}
state = collections.defaultdict(frozenset)  # qubit -> frozenset of monomials (frozenset of sel idx)
for i, q in enumerate(sel):
    state[q] = frozenset([frozenset([i])])
def mul(a, b):
    out = collections.Counter()
    for m1 in a:
        for m2 in b:
            out[m1 | m2] ^= 1
    return frozenset(m for m, v in out.items() if v)
ops = collections.Counter()
monos_created = []
for line in str(c).splitlines():
    p = line.split()
    if not p: continue
    op = p[0]
    ops[op] += 1
    qs = [int(x[1:]) for x in p[1:] if x.startswith('q')]
    if op == 'CX':
        a, t = qs
        state[t] = state[t] ^ state[a]
    elif op == 'CCX':
        a, b, t = qs
        prod = mul(state[a], state[b])
        if not state[t]:
            monos_created.append(prod)
        state[t] = state[t] ^ prod
    elif op == 'X':
        state[qs[0]] = state[qs[0]] ^ frozenset([frozenset()])
    elif op == 'R':
        state[qs[0]] = frozenset()
    elif op == 'HMR':
        state[qs[0]] = frozenset()
    elif op in ('CZ', 'CCZ', 'Z', 'NEG', 'APPEND_TO_REGISTER', 'REGISTER'):
        pass
    else:
        print('unhandled', line)
print('ops', dict(ops))
deg = collections.Counter()
for m in monos_created:
    deg[tuple(sorted(len(x) for x in m))[:3]] += 1
print('created products (first terms degree):', deg.most_common(15))
allm = set()
for name, qs in sorted(words.items()):
    for q in qs:
        allm |= set(state[q])
print('distinct monomials in outputs', len(allm))
dd = collections.Counter(len(m) for m in allm)
print('degree dist', sorted(dd.items()))
# which selection bits appear
print('single-mono products:', sum(1 for m in monos_created if len(m)==1), 'of', len(monos_created))
