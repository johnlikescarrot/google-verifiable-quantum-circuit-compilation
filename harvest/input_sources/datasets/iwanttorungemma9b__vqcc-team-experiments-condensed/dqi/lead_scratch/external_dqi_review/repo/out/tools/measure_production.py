"""Measure the bundle's production look-ahead converter (self-contained forward,
token-carrying reverse) at d=35, w=12."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import measure

measure.stock_scope()
import kickmix as km  # noqa: E402
import safe_scalar.converter as conv  # noqa: E402


def build_forward(b, A, B):
    return conv.convert_safe(b, A, B, reverse=False)


def measure_phase(reverse, token_fn_state):
    b = km.CircuitBuilder()
    A = [b.alloc_qubits(12) for _ in range(35)]
    B = [b.alloc_qubits(12) for _ in range(35)]
    token = token_fn_state
    conv.convert_safe(b, A, B, reverse=reverse, phase_token=token)
    circ = b.finish_circuit()
    data = [q for w in A + B for q in w]
    sim = km.Simulator(batch_size=1, debug_print=False, counting_operations=True, seed=0)
    sim.use_same_registers_as(circ)
    import numpy as np
    sim.write_across_shots(km.array(data), np.zeros((len(data), 1), dtype=bool))
    sim.do(circ)
    return sim.operation_statistics().num_toffoli_like, circ.num_qubits


# Build a forward pass to generate the phase token, then time each direction.
b = km.CircuitBuilder()
A = [b.alloc_qubits(12) for _ in range(35)]
B = [b.alloc_qubits(12) for _ in range(35)]
token = conv.convert_safe(b, A, B, reverse=False)
fwd = b.finish_circuit()
import numpy as np
sim = km.Simulator(batch_size=1, debug_print=False, counting_operations=True, seed=0)
sim.use_same_registers_as(fwd)
data = [q for w in A + B for q in w]
sim.write_across_shots(km.array(data), np.zeros((len(data), 1), dtype=bool))
sim.do(fwd)
print('production forward', sim.operation_statistics().num_toffoli_like, 'qubits', fwd.num_qubits)

# reverse needs a fresh token of the same shape (values are irrelevant to counts)
b2 = km.CircuitBuilder()
A2 = [b2.alloc_qubits(12) for _ in range(35)]
B2 = [b2.alloc_qubits(12) for _ in range(35)]
tok2 = conv.convert_safe(b2, A2, B2, reverse=False)
rev = b2.finish_circuit()
sim2 = km.Simulator(batch_size=1, debug_print=False, counting_operations=True, seed=0)
sim2.use_same_registers_as(rev)
data2 = [q for w in A2 + B2 for q in w]
sim2.write_across_shots(km.array(data2), np.zeros((len(data2), 1), dtype=bool))
sim2.do(rev)
print('production forward(2)', sim2.operation_statistics().num_toffoli_like, 'qubits', rev.num_qubits)

# now the reverse with the token
b3 = km.CircuitBuilder()
A3 = [b3.alloc_qubits(12) for _ in range(35)]
B3 = [b3.alloc_qubits(12) for _ in range(35)]
tok3 = conv.convert_safe(b3, A3, B3, reverse=False)
conv.convert_safe(b3, A3, B3, reverse=True, phase_token=tok3)
pair = b3.finish_circuit()
sim3 = km.Simulator(batch_size=1, debug_print=False, counting_operations=True, seed=0)
sim3.use_same_registers_as(pair)
data3 = [q for w in A3 + B3 for q in w]
sim3.write_across_shots(km.array(data3), np.zeros((len(data3), 1), dtype=bool))
sim3.do(pair)
tot = sim3.operation_statistics().num_toffoli_like
print('production forward+reverse', tot, 'qubits', pair.num_qubits,
      '=> reverse', tot - sim2.operation_statistics().num_toffoli_like)
