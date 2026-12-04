"""Build the exact seven-Toffoli q58 release in the V11 high-phase interval."""
from pathlib import Path
import hashlib, json, re, shutil
import kickmix as km

W = Path('/workspaces/dfthc_work/sol_inv2')
source = 'out/analysis/lead_13b5bf7a.kmx'
proof_path = W / 'out/analysis/lead_13b5bf7a_width_exact_certificates.json'
proof = json.loads(proof_path.read_text())
record = next(r for r in proof['certified']
              if r['target'] == 58 and r['start'] == 16129 and r['stop'] == 16846)
start, stop, target = record['start'], record['stop'], record['target']
assert record['errors'] == []
lines = (W / source).read_text().splitlines()
for n in range(start + 1, stop):
    assert f'q{target}' not in lines[n - 1].split(), (n, lines[n - 1])
assert not lines[start - 1].startswith('PUSH_CONDITION')
assert not lines[stop - 1].startswith('PUSH_CONDITION')

def parse_poly(terms):
    const = False
    linear = set()
    edges = set()
    for term in terms:
        if len(term) == 0:
            const = not const
        elif len(term) == 1:
            j = term[0]
            if j in linear: linear.remove(j)
            else: linear.add(j)
        elif len(term) == 2:
            i, j = sorted(term)
            assert i != target and j != target
            edge = (i, j)
            if edge in edges: edges.remove(edge)
            else: edges.add(edge)
        else:
            raise ValueError(term)
    return const, linear, edges

def factor_poly(terms):
    const, linear, edges = parse_poly(terms)
    factors = []
    while edges:
        p, q = min(edges)
        a = {p} | {j for i, j in edges if i == q and j not in (p, q)}
        a |= {i for i, j in edges if j == q and i not in (p, q)}
        b = {q} | {j for i, j in edges if i == p and j not in (p, q)}
        b |= {i for i, j in edges if j == p and i not in (p, q)}
        generated = set()
        vars_ = sorted(a | b)
        for idx, i in enumerate(vars_):
            for j in vars_[idx + 1:]:
                coeff = ((i in a and j in b) ^ (j in a and i in b))
                if coeff: generated.add((i, j))
        edges ^= generated
        factors.append((p, q, a, b))
    for _, _, a, b in factors:
        for j in a & b:
            if j in linear: linear.remove(j)
            else: linear.add(j)
    return const, linear, factors

const, linear, factors = factor_poly(record['reload']['terms'])
assert len(factors) == record['reload']['formal_ands'] == 7, (len(factors), record['reload']['formal_ands'])

maxbit = max(int(v) for line in lines for v in re.findall(r'\bb(\d+)\b', line))
fresh = maxbit + 1
out = []
for n, line in enumerate(lines, 1):
    if n == stop:
        for p, q, a, b in factors:
            prea = [(j, p) for j in sorted(a) if j != p]
            preb = [(j, q) for j in sorted(b) if j != q]
            out.extend(f'CX q{u} q{v}' for u, v in prea)
            out.extend(f'CX q{u} q{v}' for u, v in preb)
            out.append(f'CCX q{p} q{q} q{target}')
            out.extend(f'CX q{u} q{v}' for u, v in reversed(preb))
            out.extend(f'CX q{u} q{v}' for u, v in reversed(prea))
        if const: out.append(f'X q{target}')
        out.extend(f'CX q{j} q{target}' for j in sorted(linear))
    out.append(line)
    if n == start:
        out.append(f'HMR q{target} b{fresh}')
        for term in record['erase']['terms']:
            if len(term) == 0: out.append(f'Z q{target} if b{fresh}')
            elif len(term) == 1: out.append(f'Z q{term[0]} if b{fresh}')
            elif len(term) == 2: out.append(f'CZ q{term[0]} q{term[1]} if b{fresh}')
            else: raise ValueError(term)

circuit = km.Circuit('\n'.join(out))
dest = W / 'out/candidates/lead_13b5bf7a_q58_v1'
dest.mkdir(exist_ok=False)
circuit.to_file(str(dest / 'invsqrt.kmb'), format='kmb')
circuit.to_file(str(dest / 'invsqrt.kmx'), format='kmx')
shutil.copy2(proof_path, dest / 'width_certificates.json')
sha = hashlib.sha256((dest / 'invsqrt.kmb').read_bytes()).hexdigest()
(dest / 'reload_factorization.json').write_text(json.dumps(
    dict(constant=const, linear=sorted(linear), factors=[dict(pivot_a=p, pivot_b=q,
    a=sorted(a), b=sorted(b)) for p, q, a, b in factors]), indent=2))
(dest / 'PROVENANCE.md').write_text(f'''# 13b5bf7a q58 high-phase width component\n\nBuilt from `{source}` (parent KMB SHA-256 `13b5bf7a18bce52a19c17e929869b852c0a1bb58d1d49bd7781570cc9ca762c9`) using `out/tools/build_lead_13b5_q58_eviction.py`. Candidate KMB SHA-256: `{sha}`.\n\nThe exact all-input/all-outcome certificate proves the q58 erase and reload polynomials at boundaries {start} and {stop}. The erase uses outcome-conditioned Z/CZ repair. The reload polynomial is factored into {len(factors)} affine-product terms and synthesized with {len(factors)} CCXs. This frees 11 high-phase 62-live intervals for +7 Toffolis. Full candidate audit is pending; this is a Q62 width component.\n''')
print(json.dumps(dict(candidate=str(dest), sha256=sha, start=start, stop=stop,
                      covered_peaks=record['covered_peaks'], ccx=len(factors),
                      erase_terms=len(record['erase']['terms'])), indent=2))
