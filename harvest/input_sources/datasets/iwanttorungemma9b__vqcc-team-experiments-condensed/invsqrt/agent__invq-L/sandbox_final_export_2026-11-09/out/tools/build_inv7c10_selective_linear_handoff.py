#!/usr/bin/env python3
"""Build and exactly check the selective handoff after the open W54 prefix.

The source's 271-CX/9-SWAP block is retained as a logical decoder update.
Only q41 is materialized before its first nonlinear use. q28/q20/q21 are
unchanged by that block and keep their source HMR values. After q28 is measured,
its released wire carries logical q25 through the next source CCX/HMR window.
The output is an encoded state: the JSON records all source logical address
functions and all actual physical functions for the next-stage recoder.
"""
from pathlib import Path
import hashlib, json, random, re, sys
import kickmix as km

ROOT = Path('/home/user/work')
sys.path.insert(0, str(ROOT/'bundle/inv_solb/tools'))
from compress_lookup import Compiler, M

probe = json.loads((ROOT/'out/analysis/inv7c10_native_stale_rebased_open_prefix_probe.json').read_text())
prefix = json.loads((ROOT/'out/analysis/modules/inv7c10_native_stale_rebased_exact_prefix.json').read_text())
source = (ROOT/'out/analysis/inv_7c10edba.kmx').read_text().splitlines()
physical = {int(k): int(v,16) for k,v in probe['actual_physical_output_functions'].items()}
virtual = {int(k): int(v,16) for k,v in probe['actual_virtual_output_functions'].items()}
initial = {**physical, **virtual}

def apply(q, p):
    op=p[0]
    ids=[int(x[1:]) for x in p[1:] if x.startswith('q') and x[1:].isdigit()]
    if op == 'X': q[ids[0]] ^= M
    elif op == 'CX': q[ids[1]] ^= q[ids[0]]
    elif op == 'CCX': q[ids[2]] ^= q[ids[0]] & q[ids[1]]
    elif op == 'SWAP': q[ids[0]],q[ids[1]]=q[ids[1]],q[ids[0]]
    elif op == 'HMR': q[ids[0]]=0
    else: raise AssertionError(p)

# Replay source semantics over the 256 address rows.
expected=[0]*62
for q,v in initial.items(): expected[q]=v
source_measure_inputs={}
for line_no in range(15654,15942):
    p=source[line_no-1].split()
    if p[0]=='HMR': source_measure_inputs[line_no]=expected[int(p[1][1:])]
    apply(expected,p)

# Fit the net q41 correction against the unchanged 39-wire physical address
# basis. The fit excludes q41, so it can be added to q41 in place.
basis_q=sorted(physical)
basis=[physical[q] for q in basis_q]+[0]*7
compact={int(k):int(v) for k,v in prefix['output_logical_to_physical'].items()}
free_slots=sorted(set(range(54))-set(compact.values()))
zero_logicals=[q for q in (26,27,28) if physical[q]==0 and str(q) not in prefix['output_logical_to_physical']]
assert len(free_slots)==3 and len(zero_logicals)==3
for q,slot in zip(zero_logicals,free_slots): compact[q]=slot
target=basis_q.index(41)
delta=expected[41]^physical[41]
c=object.__new__(Compiler)
c.v=basis.copy()
c.rng=random.Random(960041)
factors,linear=Compiler.quadratic(c,delta,excluded=target,attempts=128)
got=M if linear&1 else 0
for j,v in enumerate(basis):
    if linear>>(j+1)&1: got ^= v
for a,b in factors: got ^= a&b
assert got==delta

# Let the fitter build each product in place. No clean work qubit is needed.
c.wires=[compact[q] for q in basis_q]+[compact[28]]*7
c.out=[]
if linear & 1:
    c.emit('X',target)
for j in range(len(basis)):
    if linear >> (j+1) & 1:
        c.emit('CX',j,target)
for a,b in factors:
    c.and_into(a,b,target)
assert c.v[target]==expected[41]
assert all(int(tok[1:]) in set(compact.values()) for line in c.out for tok in line.split()[1:] if tok.startswith('q'))

# Preserve q28's measurement, then rebind its released wire as q25. The rest
# of the linear prefix is represented by the logical-function map, not replayed.
suffix=[
    'HMR q28 b14000',
    'X q28',
    'CX q20 q28',
    'CCX q41 q19 q28',
    'CX q21 q26',
    'CCX q28 q20 q26',
    'HMR q20 b326',
    'HMR q21 b327',
]
def compact_line(line):
    def repl(m):
        q=int(m.group(1))
        logical=28 if q==25 else q
        return f'q{compact[logical]}'
    return re.sub(r'q(\d+)',repl,line)
fragment=c.out+[compact_line(x) for x in suffix]

# Independent emitted-gate replay on every address.
actual=[0]*54
for q,v in physical.items(): actual[compact[q]]=v
emitted_measure_inputs={}
for line in fragment:
    p=line.split()
    if p[0]=='HMR':
        n=15934 if p[2]=='b14000' else (15940 if p[2]=='b326' else 15941)
        emitted_measure_inputs[n]=actual[int(p[1][1:])]
    apply(actual,p)

assert emitted_measure_inputs[15934]==source_measure_inputs[15934]
assert emitted_measure_inputs[15940]==source_measure_inputs[15940]
assert emitted_measure_inputs[15941]==source_measure_inputs[15941]
assert actual[compact[41]]==expected[41]
assert actual[compact[28]]==expected[25]  # q25 reuses q28 after its HMR
assert actual[compact[26]]==expected[26]
assert actual[compact[20]]==expected[20]==0 and actual[compact[21]]==expected[21]==0

# HMR's outcome-dependent phase is (-1)^(outcome*input_bit). Compare all eight
# local outcome strings; the four earlier prefix outcomes are independent and
# already checked by the open-prefix probe, so include their 16-way product.
phase_checks=0
for addr in range(256):
    for m in range(8):
        src_phase=((m>>0)&1 and ((source_measure_inputs[15934]>>addr)&1)) ^ \
                  ((m>>1)&1 and ((source_measure_inputs[15940]>>addr)&1)) ^ \
                  ((m>>2)&1 and ((source_measure_inputs[15941]>>addr)&1))
        out_phase=((m>>0)&1 and ((emitted_measure_inputs[15934]>>addr)&1)) ^ \
                  ((m>>1)&1 and ((emitted_measure_inputs[15940]>>addr)&1)) ^ \
                  ((m>>2)&1 and ((emitted_measure_inputs[15941]>>addr)&1))
        assert src_phase==out_phase
        phase_checks+=1

# Record the source's logical address state and actual physical address state
# so a later recoder can continue from this encoded boundary.
logical_map={str(q):hex(expected[q]) for q in range(14,62)}
actual_map={str(q):hex(actual[compact[q]]) for q in sorted(set(basis_q)|{20,21,26,28,41}) if q in compact and actual[compact[q]]}
out_dir=ROOT/'out/analysis/modules'
out_dir.mkdir(parents=True,exist_ok=True)
kmx=out_dir/'inv7c10_selective_linear_handoff.kmx'
compiled=km.Circuit('\n'.join(fragment))
kmb=out_dir/'inv7c10_selective_linear_handoff.kmb'
compiled.to_file(str(kmb),format='kmb')
compiled.to_file(str(kmx),format='kmx')
roundtrip=km.Circuit.from_file(kmb,format='kmb')
assert compiled==roundtrip
counts={}
for line in fragment:
    op=line.split()[0]
    counts[op]=counts.get(op,0)+1
meta={
    'evidence':'partial-check: exact 256-address source replay and independent emitted-gate replay; HMR input and phase checks',
    'source_lines_replaced':[15654,15941],
    'source_linear_span_lines':[15654,15933],
    'source_linear_span_ops':{'CX':271,'SWAP':9},
    'strategy':'compose the CX/SWAP decoder map; materialize only q41 for CCX line 15937; reuse measured q28 physical wire as q25',
    'width':54,
    'input_logical_to_physical':{str(k):v for k,v in compact.items()},
    'input_zero_slot_bindings':{str(q):compact[q] for q in zero_logicals},
    'output_logical_to_physical_updates':{'25':compact[28],'28':None,'41':compact[41],'26':compact[26],'20':None,'21':None},
    'extra_materialization_ccx':len(factors),
    'q41_factors':[{'a':hex(a),'b':hex(b)} for a,b in factors],
    'emitted_gate_counts':counts,
    'measurement_input_equal':{'q28_line15934':True,'q20_line15940':True,'q21_line15941':True},
    'phase_equal_address_local_outcomes':phase_checks,
    'phase_equal_including_4_open_prefix_outcomes':phase_checks*16,
    'exact_named_output_checks':{'q41':True,'q25_on_physical_q28':True,'q26':True,'q20_reset':True,'q21_reset':True},
    'logical_source_address_truth_tables_at_output':logical_map,
    'actual_physical_address_truth_tables_at_output':actual_map,
    'kmx':str(kmx),
    'kmx_sha256':hashlib.sha256(kmx.read_bytes()).hexdigest(),
    'kmb':str(kmb),
    'kmb_sha256':hashlib.sha256(kmb.read_bytes()).hexdigest(),
    'kmb_roundtrip_equal':True,
    'limitation':'Encoded boundary, not a source-identity output boundary. Remaining logical q values are provided as truth tables; the next consumer still needs recoding.'
}
json_path=out_dir/'inv7c10_selective_linear_handoff.json'
json_path.write_text(json.dumps(meta,indent=2)+'\n')
print(json.dumps({k:v for k,v in meta.items() if k not in ('logical_source_address_truth_tables_at_output','actual_physical_address_truth_tables_at_output','q41_factors')},indent=2))
