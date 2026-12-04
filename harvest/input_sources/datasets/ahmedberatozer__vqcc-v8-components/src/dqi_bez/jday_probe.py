"""Component Toffoli costs of agent14's amplitude conversion by ablation (n=35).

Run from initial_experiments/6/agent14 with env14.sh.
"""
import sys, json
import kickmix as km
import derivative_inverse_raw as raw
import derivative_inverse_deferred_compact as D

n = int(sys.argv[1]) if len(sys.argv) > 1 else 35


def run(label, **patch):
    saved = {}
    for name, value in patch.items():
        owner, attr = name.split('.')
        obj = {'raw': raw, 'DP': raw.DPArithmetic}[owner]
        saved[(obj, attr)] = getattr(obj, attr)
        setattr(obj, attr, value)
    try:
        out = {}
        for inv in (False, True):
            c = D.build(n, inv)
            out['inv' if inv else 'fwd'] = dict(T=c.operation_statistics().num_toffoli_like, Q=c.num_qubits)
        return out
    finally:
        for (obj, attr), v in saved.items():
            setattr(obj, attr, v)


res = {}
res['full'] = run('full')
res['no_bez'] = run('no_bez', **{'raw.bezout_apply': lambda *a, **k: None})
res['no_tri'] = run('no_tri', **{'DP.triangular': lambda *a, **k: None})
res['no_bez_no_tri'] = run('nbnt', **{'raw.bezout_apply': lambda *a, **k: None, 'DP.triangular': lambda *a, **k: None})
for d in ('fwd', 'inv'):
    f = res['full'][d]['T']
    print(d, 'full', f, 'bez', f - res['no_bez'][d]['T'], 'tri', f - res['no_tri'][d]['T'],
          'rest', res['no_bez_no_tri'][d]['T'], 'Q', res['full'][d]['Q'], 'Q no_bez', res['no_bez'][d]['Q'])
print(json.dumps(res))
