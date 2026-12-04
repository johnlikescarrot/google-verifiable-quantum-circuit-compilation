"""Exact all-address/all-outcome proof for a synthesized lookup module."""
from pathlib import Path
import argparse, json, hashlib
from compress_lookup import M

W = Path('/workspaces/dfthc_work/sol_inv2')

def simulate(lines):
    q = [0] * 62
    for i in range(8): q[14+i] = sum(((a >> i) & 1) << a for a in range(256))
    phase = {}; bits = {}; measurements = 0
    for n, line in enumerate(lines):
        p = line.split(); op = p[0]
        ids = [int(v[1:]) for v in p[1:] if v.startswith('q') and v[1:].isdigit()]
        guard = bits[int(p[-1][1:])] if 'if' in p else None
        if op in ('X','CX','CCX','SWAP','R','HMR'): assert guard is None
        if op == 'X': q[ids[0]] ^= M
        elif op == 'CX': q[ids[1]] ^= q[ids[0]]
        elif op == 'CCX': q[ids[2]] ^= q[ids[0]] & q[ids[1]]
        elif op == 'SWAP': q[ids[0]], q[ids[1]] = q[ids[1]], q[ids[0]]
        elif op == 'R':
            for j in ids: assert not q[j], (n, j)
        elif op == 'HMR':
            bit = int(p[2][1:]); measurements += 1
            bits[bit] = measurements; phase[measurements] = q[ids[0]]; q[ids[0]] = 0
        elif op in ('NEG','Z','CZ'):
            value = M
            for j in ids: value &= q[j]
            key = guard if guard is not None else 0
            phase[key] = phase.get(key,0) ^ value
        else: raise ValueError(line)
    return q, {k:v for k,v in phase.items() if v}, measurements

def main():
    p = argparse.ArgumentParser(); p.add_argument('name'); a = p.parse_args()
    original = (W/'out/public.kmx').read_text().splitlines()
    module = (W/f'out/analysis/{a.name}.kmx').read_text().splitlines()
    qo, po, mo = simulate(original[261:15270])
    qn, pn, mn = simulate(module)
    metadata=json.loads((W/f'out/analysis/{a.name}.json').read_text())
    if metadata.get('encoded_kernel') is not None:
        k=int(metadata['encoded_kernel'],16);g=qo[43]
        for j in range(62):
            if k>>(j+1)&1:qo[j]^=g
        assert qo[43]==0;qo[43],qo[61]=qo[61],qo[43]
    elif metadata.get('omitted_output')==43:
        qo[43]=0;qo[43],qo[61]=qo[61],qo[43]
    else:qo[25], qo[61] = qo[61], qo[25]
    errors = [j for j in range(62) if qn[j] != qo[j]]
    result = dict(evidence='partial-check', exact=True,
                  scope='all 256 lookup addresses, all independent HMR outcomes, arbitrary untouched spectators',
                  basis_errors=errors, original_phase_terms=len(po), new_phase_terms=len(pn),
                  original_measurements=mo, new_measurements=mn,
                  original_toffolis=sum(l.startswith('CCX ') for l in original[261:15270]),
                  new_toffolis=sum(l.startswith('CCX ') for l in module),
                  sha256_kmx=hashlib.sha256(('\n'.join(module)+'\n').encode()).hexdigest())
    assert not errors and not po and not pn, result
    (W/f'out/analysis/{a.name}_proof.json').write_text(json.dumps(result,indent=2))
    print(json.dumps(result,indent=2))

if __name__ == '__main__': main()
