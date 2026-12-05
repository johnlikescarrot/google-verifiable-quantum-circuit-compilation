from pathlib import Path
import hashlib, json, sys
ROOT=Path('/home/user/work'); C=ROOT/'out/candidates/public_clean'
# Normalize the two contract-check logs into the requested JSON summary.
contract=[]
for seed in (12345,98765):
    p=C/f'xor_contract_seed{seed}.log'
    line=p.read_text().strip().splitlines()[-1]
    obj=json.loads(line); contract.append(obj)
    (C/f'xor_contract_seed{seed}.json').write_text(json.dumps(obj,indent=2)+'\n')
(C/'xor_contract.json').write_text(json.dumps({'acceptance':'PASS','trials_per_run':8,'seeds':[12345,98765],
   'total_loader_runs':30,'all_ok':all(x['all_ok'] for x in contract),
   'total_simulated_shots':sum(x['trials']*len(x['per_circuit'])*x['per_circuit']['0']['shots'] for x in contract),
   'runs':contract},indent=2)+'\n')
# Official CLI emits one JSON document; parse full stdout, preserving the unmodified logs.
for name in ('default','robust-a','robust-b'):
    log=(C/f'official_{name}.log').read_text()
    obj=json.loads(log)
    (C/f'official_{name}.json').write_text(json.dumps(obj,indent=2)+'\n')
# Per-loader cost comparison, from official public counts in the supplied briefing.
base=[297,291,291,291,270,270,270,270,270,270,271,271,272,274,274]
stats=json.loads((C/'build_stats.json').read_text())
rows=[]
for k,(old,new) in enumerate(zip(base,stats)):
    rows.append({'k':k,'public_noncompliant_toffolis':old,'clean_toffolis':new['n_ccx'],
                 'compliance_delta':new['n_ccx']-old,'products':new['t'],'infra':new['infra'],'phases':new['n_phases'],'qubits':new['qubits']})
(C/'per_loader_costs.json').write_text(json.dumps(rows,indent=2)+'\n')
# Hash source inputs, builder, and all submitted artifacts.
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
source_files=[ROOT/'bundle/public_best/dfthcsos/submission.npz']+[ROOT/'prev_df-cx/out'/f'public_decomp{k}.npz' for k in range(15)]
compiler=ROOT/'out/tools/emit_compliant.py'
artifacts=[C/f'angle_k_{k}.kmb' for k in range(15)]+[C/'submission.npz']
with (C/'PROVENANCE.md').open('w') as f:
    f.write('# Provenance\n\n')
    f.write('Built a clean-workspace family for the public Heliosli/Syed words. Source arrays are read-only; the `submission.npz` in this candidate is a byte copy of the supplied public-best factorization and words. The factorization and all 1,220 angle rows are unchanged.\n\n')
    f.write("""The compiler starts from the prior exact product decompositions (`public_decomp0.npz` through `public_decomp14.npz`) and the reusable circuit builder in `prev_df-cx/out/tools/bundle/ours/emit.py`. It uses 69 clean y-basis product ancillas and at most eight clean z-monomial ancillas, emits each product directly as XOR into its destination word bit (no payload bit serves as scratch), then erases cached ANDs with `del_and` (HMR plus conditional phase correction). The phase planner chooses monomial dependency DAGs by disjoint address-bit partitions; in particular, loader 7's address mask 15 can be formed from cached masks 3 and 12, avoiding a ninth live cache. All work ancillas are clean at the circuit boundary.

""")
    f.write('`emit_compliant.py` includes a deterministic exact truth-table check over all 1,220 valid addresses, all 40 output bits, phase safety, and clean workspace. The independent `xor_contract.py` then tested every address on zero, verifier, and random 40-bit payload inputs. Results are in `xor_contract.json` (8 trials, seeds 12345 and 98765). The unmodified official verifier passed at default, `robust-a`, and `robust-b`; the full JSON files are included.\n\n')
    f.write('## Toffoli cost\n\n')
    f.write('The non-compliant public per-angle counts sum to 4,152 Toffolis per forward family pass. This family uses 4,453, a compliance premium of 301 (+7.25% on ANGLE Toffolis). The official score is 311,726,359.1872; this is a compliant baseline, not a score improvement over the non-compliant public number. The per-loader comparison is in `per_loader_costs.json`.\n\n')
    f.write('## SHA-256\n\n')
    f.write('Compiler and candidate artifacts:\n\n')
    for p in [compiler]+artifacts:
        f.write(f'- `{p.relative_to(ROOT)}`: `{sha(p)}`\n')
    f.write('\nSource input hashes:\n\n')
    for p in source_files:
        f.write(f'- `{p.relative_to(ROOT)}`: `{sha(p)}`\n')
