"""Static Toffoli / width of round17 phase-stage pieces (n=35 numerator, monic degree-35 locator)."""
import sys, json
from collections import Counter
sys.path.insert(0, '/mnt/c/Users/omen/Desktop/quantumAI/paradigm/dqi/bez')
import r17_env
M = r17_env.setup()
runtime, H, C, poly = M['runtime'], M['hankel_half'], M['C'], M['poly']


def regs(b, size=35):
    num = [b.create_quantum_register(12, name=f'o{i}') for i in range(size)]
    den = [b.create_quantum_register(12, name=f's{i+1}') for i in range(size)]
    return num, den


def stat(b):
    c = b.finish_circuit()
    return dict(T=c.operation_statistics().num_toffoli_like, Q=c.num_qubits)


out = {}
for reverse in (False, True):
    b = runtime.make_builder(); num, den = regs(b); cnt = Counter()
    H.transform(b, num, den, reverse=reverse, counts=cnt, border=C.central_border)
    out[f'transform_{"rev" if reverse else "fwd"}'] = dict(**stat(b), counts=dict(cnt))
    # border alone
    b = runtime.make_builder(); num, den = regs(b); cnt = Counter()
    locator = list(reversed(den)); a, bb = locator[::2], locator[1::2]
    omega = list(reversed(num)); c_, dd = omega[::2], omega[1::2]
    C.central_border(b, bb, a[:-1], [c_[:-1], dd], cnt, reverse=reverse, monic=True)
    out[f'border_{"rev" if reverse else "fwd"}'] = dict(**stat(b), counts=dict(cnt))
    b = runtime.make_builder(); num, den = regs(b)
    k = poly.barnett(b, list(reversed(den)), H.output_words(num), reverse=reverse)
    out[f'barnett_{"rev" if reverse else "fwd"}'] = dict(**stat(b), products=k)
print(json.dumps(out, indent=1))
