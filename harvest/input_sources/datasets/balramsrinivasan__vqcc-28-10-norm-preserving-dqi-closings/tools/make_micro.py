"""usage: make_micro.py SYED_V12_SRC OUT_DIR   (Apache-2.0; see LICENSE)
Write micro kmx files: prefix, prefix+orig closing, prefix+patched closing (Agent A patch 1, verbatim from bundle)."""
import os, sys, importlib.util
OUT = os.path.abspath(sys.argv[2]); os.makedirs(OUT, exist_ok=True)
SRC = sys.argv[1]  # Syed Asad Ali's v12 DQI builder source tree (his dataset version 12), the 'src' folder
sys.path.insert(0, os.environ.get('KICKMIX', '.'))
os.chdir(SRC); sys.path.insert(0, SRC + '/controller_work/after_v3/integration_v7')
import kickmix as km
import v7_pipeline as P
P.configure()
import gf24_nested_norm as A24
ORIG = A24.emit_closing
# patched function: verbatim from Agent A's build script (bundle), exec'd with the same imports
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'closing_norm_preserving_body.py')).read()
start, end = 0, len(src)
import nested_norm_inverse as Prior, narrow_field130 as Narrow
from tower_inverse import (quadratic_basis, apply_inplace_linear, init_norm, erase_norm, xor_product, phase_product, kernel)
ns = dict(A24=A24, Prior=Prior, Narrow=Narrow, quadratic_basis=quadratic_basis, apply_inplace_linear=apply_inplace_linear,
          init_norm=init_norm, erase_norm=erase_norm, xor_product=xor_product, phase_product=phase_product, kernel=kernel,
          _orig_a24_emit_closing=ORIG)
exec(compile(src[start:end], 'patch1', 'exec'), ns)
PATCH = ns['emit_closing_norm_preserving']
def build(closing):
    b = km.CircuitBuilder()
    s = b.create_quantum_register(24, 'source'); v = b.create_quantum_register(24, 'value')
    rec = A24.emit_prefix(b, s, v)
    if closing: closing(b, s, v, rec)
    return b.finish_circuit()
for name, cl in (('pre', None), ('orig', ORIG), ('patch', PATCH)):
    c = build(cl); st = c.operation_statistics()
    c.to_file(f'{OUT}/m_{name}.kmx', format='kmx')
    print(name, 'Q', c.num_qubits, 'T', st.num_toffoli_like, flush=True)
