"""Exclusive/inclusive Toffoli profile of round17's central_border (n=17 half degree) via INFO_TAG markers."""
import sys, json, re
from collections import Counter, defaultdict
sys.path.insert(0, '/mnt/c/Users/omen/Desktop/quantumAI/paradigm/dqi/bez')
import r17_env
M = r17_env.setup()
runtime, H, C = M['runtime'], M['hankel_half'], M['C']
import border_circuit as BC
import inplace_poly as poly

B = [None]


def tag(s):
    nb = B[0]
    native = getattr(nb, 'native', nb)
    native.info_tag(s)


def wrap(owner, name, label):
    orig = getattr(owner, name)

    def inner(*a, **k):
        tag(f'@push:{label}')
        try:
            return orig(*a, **k)
        finally:
            tag(f'@pop:{label}')
    setattr(owner, name, inner)


wrap(C.Scaling, '__init__', 'Scaling.init(zero+inverse)')
wrap(C.Scaling, 'apply', 'Scaling.apply')
wrap(C.Scaling, 'close', 'Scaling.close')
for mod in (C,):
    wrap(mod, 'product', 'product')
    wrap(mod, 'divide_locator', 'divide_locator')
    wrap(mod, 'controlled_scale', 'controlled_scale')
    wrap(mod, 'rotate', 'rotate(gap)')
    wrap(mod, 'low_space_scale', 'ldu_scale')
for meth in ('middle', 'predicate', 'push', 'pop', 'read', 'unread', 'prefix_xor', 'masked_products'):
    if hasattr(C.CentralGap, meth):
        wrap(C.CentralGap, meth, f'Gap.{meth}')
reverse = len(sys.argv) > 1 and sys.argv[1] == 'rev'
b = runtime.make_builder(); B[0] = b
s = 35
num = [b.create_quantum_register(12, name=f'o{i}') for i in range(s)]
den = [b.create_quantum_register(12, name=f's{i+1}') for i in range(s)]
H.transform(b, num, den, reverse=reverse, counts=Counter(), border=C.central_border)
c = b.finish_circuit()
print('T', c.operation_statistics().num_toffoli_like, 'Q', c.num_qubits)
stack = []; excl = Counter(); incl = Counter(); calls = Counter()
TOF = ('CCX', 'CCZ', 'CSWAP')
for line in str(c).splitlines():
    if line.startswith('INFO_TAG'):
        t = line.split('"')[1]
        if t.startswith('@push:'):
            stack.append(t[6:]); calls[t[6:]] += 1
        elif t.startswith('@pop:'):
            assert stack and stack[-1] == t[5:], (stack[-3:], t)
            stack.pop()
        continue
    op = line.split(' ', 1)[0]
    if op in TOF:
        top = stack[-1] if stack else '(outer: reductions, Barnett, basis)'
        excl[top] += 1
        for l in set(stack):
            incl[l] += 1
print(f'{"label":40s} {"calls":>6s} {"excl":>8s} {"incl":>8s} {"excl/call":>9s}')
for l, v in sorted(excl.items(), key=lambda x: -x[1]):
    print(f'{l:40s} {calls[l]:6d} {v:8d} {incl[l]:8d} {v/max(1,calls[l]):9.1f}')
