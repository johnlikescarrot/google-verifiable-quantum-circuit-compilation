"""Build the ported dqi decoder with Kozykorpesh's four reversible-scheduling gadgets, emit the uncompute op stream.

Input: circuits/dynmask (written by make_dyn.py). Copies it to circuits/dynmask_k, adds the two hooks the gadgets need
(the final B-bank list after the last BM round; the borrowed-template route around bm.reverse), installs
  kozy_round2_gadgets.install(top_first, pebble_last, norm_pebble)   (his round2_gadgets.py, Apache-2.0, unchanged)
  borrow_template (his run_gu_port.py, DQI_BORROW='affine', copied below with the circuit module passed in)
and builds. Measured on this port: 1,837 -> 1,789 qubits, 444,030 -> 445,410 Toffolis, verified PASS, cost 1.7241e12.
Source: kozykappa/quantum-ai-lb-score-6-68108 (gen_dqi_v6).
    UNCOMPUTE_OPS_PATH=out.ops python -u build_gadgets.py
"""
import importlib.util, json, os, shutil, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CIRC = ROOT / 'external/uncompute/tasks/dqi-reed-solomon/circuits'
sys.path[:0] = [str(ROOT / 'external/uncompute'), str(HERE)]


def edit(s, old, new):
    assert s.count(old) == 1, (s.count(old), old[:80])
    return s.replace(old, new)


def borrow_template(G, b, E, A, bm, dW):
    """Kozy's borrow_template, DQI_BORROW='affine' branch, unchanged except G is passed in."""
    bb = bm.final_bb_l

    def swaps(v):
        m = (v + 2) % 37
        first = (m + 35) % 37; second = (m + 36) % 37
        pairs = []
        if first != 35: pairs.append((35, first))
        if second == 35: second = first
        if second != 36: pairs.append((36, second))
        return pairs

    def route(reverse=False):
        with b.phase('borrow/unroute' if reverse else 'borrow/route'):
            for m in range(37):
                pairs = swaps(m - 2)
                if not pairs: continue
                values = [v & 255 for v in range(-1, 69) if (v + 2) % 37 == m]
                assert len(values) in (1, 2)
                if len(values) == 2:
                    u, v = values; diff = u ^ v; pivot = (diff & -diff).bit_length() - 1
                    changed = [i for i in range(8) if i != pivot and (diff >> i) & 1]
                    for i in changed: E.cx(dW[pivot], dW[i])
                    bits = [dW[i] for i in range(8) if i != pivot]
                    target = sum((((u >> i) & 1) ^ (((u >> pivot) & 1) if i in changed else 0)) << k
                                 for k, i in enumerate(i for i in range(8) if i != pivot))
                else:
                    changed = []; bits = dW; target = values[0]
                with G.eq_test(E, bits, target) as ctl:
                    for x, y in (reversed(pairs) if reverse else pairs):
                        E.swaps(ctl, G.word_pairs([bb[x]], [bb[y]]))
                for i in reversed(changed): E.cx(dW[pivot], dW[i])

    route()
    loan = list(bb[35]) + list(bb[36])
    A.close('borrowed_template', loan)

    def restore():
        A.reopen('borrowed_template', loan)
        route(reverse=True)
    return restore


def main():
    dst = CIRC / 'dynmask_k'
    shutil.rmtree(dst, ignore_errors=True)
    shutil.copytree(CIRC / 'dynmask', dst, ignore=shutil.ignore_patterns('__pycache__'))
    p = dst / 'circuit.py'; s = p.read_text()
    s = edit(s, '            self.round_last(bb_l)\n',
             '            self.round_last(bb_l)\n        self.final_bb_l = [bb_l[W + 1]] + bb_l[:W + 1]\n')
    s = edit(s, '    bm.run()\n', '    bm.run()\n    BORROW = BORROW_HOOK(b, E, A, bm, dW)\n')
    s = edit(s, '    bm.reverse()\n    with b.phase("unmap"):', '    BORROW()\n    bm.reverse()\n    with b.phase("unmap"):')
    p.write_text(s)
    spec = importlib.util.spec_from_file_location('dqi_dynmask_k', p)
    G = importlib.util.module_from_spec(spec); sys.modules['dqi_dynmask_k'] = G
    spec.loader.exec_module(G)
    G.BORROW_HOOK = lambda b, E, A, bm, dW: borrow_template(G, b, E, A, bm, dW)
    import kozy_round2_gadgets as R2
    print('norm certificate', R2.certify_norm_identity(G), flush=True)
    R2.install(G, top_first=True, pebble_last=True, norm_pebble=True, compact_from=70)
    b, tof = G.build()
    summ = b.phase_summary()
    print('BUILT', json.dumps({'peak_qubits': b.peak_qubits, 'emitted_toffoli': summ['total_emitted_toffoli']}), flush=True)
    b.emit()
    print('emitted', os.environ.get('UNCOMPUTE_OPS_PATH'), flush=True)


if __name__ == '__main__':
    main()
