import argparse, gc, hashlib, io, json, os, re, shutil, sys
from pathlib import Path
import numpy as np
import kickmix as km

def sha(path):
    with Path(path).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def packed(values):
    return int.from_bytes(np.packbits(values,bitorder='little').tobytes(),'little')
Q = re.compile(r'\bq(\d+)\b')
COUNT = 3133452
def choice(previous, updated, guard):
    if previous == updated:
        return previous
    no, yes = guard
    return tuple((a & no) | (b & yes) for a, b in zip(previous, updated))

def xor(a, b):
    return (a[0] & b[0]) | (a[1] & b[1]), (a[0] & b[1]) | (a[1] & b[0])

def conjunction(values, one):
    can_zero, can_one = 0, one
    for zero, yes in values:
        can_zero |= zero
        can_one &= yes
    return can_zero, can_one

def redundant_controls(wires, values, active, one):
    if not (conjunction((values[q] for q in wires), one)[1] & active):
        return None
    keep = list(wires)
    for q in wires:
        others = [r for r in keep if r != q]
        remaining = conjunction((values[r] for r in others), one)[1]
        if not (remaining & values[q][0] & active):
            keep.remove(q)
    return keep

def rewrite(circuit):
    inputs = {q.id for register in circuit.register_data.values() for q in register}
    assert inputs == set(range(22))
    one = (1 << COUNT)-1
    zero = one, 0
    unknown = one, one
    always = 0, one
    xs = np.arange(1, COUNT+1, dtype=np.uint32)
    values = [zero for _ in range(circuit.num_qubits)]
    for q in inputs:
        ones = packed((xs >> q) & 1)
        values[q] = one ^ ones, ones
    classical = {}
    frames = []
    possible_scope = one
    output = []
    changes = []
    source = io.StringIO()
    circuit.to_file(source, format='kmx')
    for index, line in enumerate(source.getvalue().splitlines()):
        operation = line.partition(' ')[0]
        body, sep, token = line.partition(' if ')
        suffix = sep+token
        wires = list(map(int, Q.findall(body)))
        if sep:
            assert token.removeprefix('!').removeprefix('b').isdigit() and token.lstrip('!').startswith('b')
            guard = classical.get(token.lstrip('!'), zero)
            if token.startswith('!'):
                guard = guard[::-1]
        else:
            guard = always
        active = possible_scope & guard[1]
        replacement = [line]
        if operation == 'PUSH_CONDITION':
            frames.append((values.copy(), classical.copy(), possible_scope, guard))
            possible_scope = active
        elif operation == 'POP_CONDITION':
            old_values, old_bits, possible_scope, scope_guard = frames.pop()
            values = [choice(a, b, scope_guard) for a, b in zip(old_values, values)]
            classical = {bit: choice(old_bits.get(bit, zero), classical.get(bit, zero), scope_guard)
                         for bit in old_bits.keys() | classical.keys()}
        elif operation == 'X':
            for q in wires:
                values[q] = choice(values[q], values[q][::-1], guard)
        elif operation == 'CX':
            a, b = wires
            values[b] = choice(values[b], xor(values[a], values[b]), guard)
        elif operation in ('CCX', 'CCZ'):
            controls = wires[:-1] if operation == 'CCX' else wires
            keep = redundant_controls(controls, values, active, one)
            if keep is None:
                replacement = []
            elif len(keep) < len(controls):
                if operation == 'CCX':
                    replacement = [f'CX q{keep[0]} q{wires[-1]}{suffix}' if keep else f'X q{wires[-1]}{suffix}']
                else:
                    gate = ('NEG', 'Z', 'CZ')[len(keep)]
                    replacement = [gate+''.join(f' q{q}' for q in keep)+suffix]
            if operation == 'CCX':
                target = wires[-1]
                product = conjunction((values[q] for q in controls), one)
                values[target] = choice(values[target], xor(values[target], product), guard)
        elif operation in ('CSWAP', 'SWAP'):
            a, b = wires[-2:]
            left, right = values[a], values[b]
            if operation == 'CSWAP':
                control = values[wires[0]]
                unequal = xor(left, right)[1]
                if not (unequal & control[1] & active):
                    replacement = []
                elif not (unequal & control[0] & active):
                    replacement = [f'SWAP q{a} q{b}{suffix}']
                new_left, new_right = choice(left, right, control), choice(right, left, control)
            else:
                new_left, new_right = right, left
            values[a], values[b] = choice(left, new_left, guard), choice(right, new_right, guard)
        elif operation in ('R', 'HMR'):
            for q in wires:
                values[q] = choice(values[q], zero, guard)
            if operation == 'HMR':
                bit = body.split()[-1]
                classical[bit] = choice(classical.get(bit, zero), unknown, guard)
        elif operation in ('BIT_STORE0', 'BIT_STORE1', 'BIT_INVERT'):
            bit = body.split()[-1]
            old = classical.get(bit, zero)
            new = zero if operation == 'BIT_STORE0' else zero[::-1] if operation == 'BIT_STORE1' else old[::-1]
            classical[bit] = choice(old, new, guard)
        elif operation not in ('Z', 'CZ', 'Z_POW', 'NEG', 'REGISTER', 'APPEND_TO_REGISTER', ''):
            raise ValueError(f'Unsupported instruction {line}')
        if replacement != [line]:
            changes.append(dict(line=index, original=line, replacement=replacement,
                                possible_active_addresses=active.bit_count()))
        output.extend(replacement)
    assert not frames
    return '\n'.join(output)+'\n', changes



def main():
    p=argparse.ArgumentParser()
    p.add_argument('--mapping',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--component-only',action='store_true')
    args=p.parse_args()
    inputs=json.loads(args.mapping.read_text(encoding='utf-8'))
    OUT=args.out;OUT.mkdir(parents=True,exist_ok=False)
    parent_path=Path(inputs['parent_inverse'])
    assert sha(parent_path)=='95621d7ee3e13d91d27b2ee8627cd96d861a2ce696a0fa3afee2e1e01465316d'
    parent=km.Circuit.from_file(parent_path,format='kmb')
    print('STAGE: exhaustive domain compiler',flush=True)
    rewritten,changes=rewrite(parent)
    assert changes==[{'line':25929,'original':'CSWAP q23 q6 q28','replacement':[],
                     'possible_active_addresses':COUNT}]
    candidate=km.Circuit(rewritten)
    assert parent.num_qubits==candidate.num_qubits==62
    assert parent.operation_statistics().num_toffoli_like==1422
    assert candidate.operation_statistics().num_toffoli_like==1421
    candidate_path=OUT/'invsqrt.kmb'
    candidate.to_file(candidate_path,format='kmb')
    assert sha(candidate_path)=='bbfa9675880e91fd43e5280a50f8ba0eeb4e0473fc98ba6284673407c927cd68'
    stream=io.StringIO();parent.to_file(stream,format='kmx');original_lines=stream.getvalue().splitlines()
    stream=io.StringIO();candidate.to_file(stream,format='kmx');new_lines=stream.getvalue().splitlines()
    assert original_lines[:25929]+original_lines[25930:]==new_lines
    prefix = km.Circuit('\n'.join(original_lines[:25929]) + '\n')
    input_register = km.array([km.q(i) for i in range(22)])
    checkpoint = km.array([km.q(i) for i in (23, 6, 28)])
    print('STAGE: independent native audit on all legal inputs',flush=True)
    audit_rows = []
    for seed in (202611070831, 202611070832):
        controls = differences = batches = negative_changes = 0
        for start in range(1, COUNT+1, 32768):
            xs = np.arange(start, min(COUNT+1, start+32768), dtype=np.uint32)
            values = ((xs[None, :] >> np.arange(22, dtype=np.uint32)[:, None]) & 1).astype(bool)
            sim = km.Simulator(batch_size=len(xs), seed=seed+batches, debug_print=False)
            sim.use_same_registers_as(parent)
            sim.write_across_shots(input_register, values)
            sim.do(prefix)
            q = sim.read_across_shots(checkpoint)
            assert not (q[0] & (q[1] ^ q[2])).any()
            controls += int(q[0].sum())
            differences += int((q[1] ^ q[2]).sum())
            if batches == 0:
                sim.do(km.Circuit('X q23' if not q[0].any() else 'X q6'))
                before = sim.read_across_shots(checkpoint)
                active = before[0] & (before[1] ^ before[2])
                if not active.any():
                    sim.do(km.Circuit('X q6'))
                    before = sim.read_across_shots(checkpoint)
                    active = before[0] & (before[1] ^ before[2])
                assert active.any()
                sim.do(km.Circuit('CSWAP q23 q6 q28'))
                after = sim.read_across_shots(checkpoint)
                assert np.array_equal(before[1] != after[1], active)
                assert np.array_equal(before[2] != after[2], active)
                negative_changes = int(active.sum())
            batches += 1
            del sim
        audit_rows.append(dict(seed=seed, inputs=COUNT, batches=batches,
                               control_one=controls, targets_differ=differences,
                               activated_swap_changed=negative_changes, active_original_swap=0))
    print(json.dumps(audit_rows, indent=2))
    (OUT/'component-audit.json').write_text(json.dumps(dict(changes=changes,
        parent_sha256=sha(parent_path),candidate_sha256=sha(candidate_path),
        native_audit=audit_rows),indent=2)+'\n',encoding='utf-8')
    if args.component_only:return
    from invsqrt import verify_submission_invsqrt as inverse
    from dqi import verify_submission_dqi as dqi
    from dfthcsos import verify as chem
    full={}
    print('STAGE: full official inverse (200540928 trials)',flush=True)
    ir=inverse.verify(candidate,inverse.ProblemSpecInvSqrt.for_n_p(10),
                      salt='',max_workers=4)
    assert ir['status']=='PASS' and ir['verified_shots']==200540928
    assert ir['circuit_sha256']==sha(candidate_path)
    full['invsqrt']=ir
    (OUT/'fresh-inverse-result.json').write_text(json.dumps(ir,indent=2)+'\n',encoding='utf-8')
    print('PASS: full inverse',flush=True)
    del parent,candidate;gc.collect()
    folder=OUT/'dfthcsos';folder.mkdir()
    for name,path in inputs.items():
        if name.startswith('dfthcsos/'):
            shutil.copyfile(path,folder/Path(name).name)
    dr=[];cr=[]
    for salt in ['','notebook-verification']:
        print('STAGE: full official DQI salt='+repr(salt),flush=True)
        circuit=km.Circuit.from_file(inputs['dqi.kmb'],format='kmb')
        row=dqi.verify(circuit,dqi.ProblemSpecDQI.benchmark_instance(),salt=salt,max_workers=4)
        assert row['status']=='PASS' and row['verified_shots']==102400
        assert row['circuit_sha256']==sha(inputs['dqi.kmb'])
        dr.append(dict(salt=salt,result=row));del circuit;gc.collect()
        (OUT/'fresh-results.json').write_text(json.dumps(dict(invsqrt=ir,dqi=dr,dfthcsos=cr),indent=2)+'\n',encoding='utf-8')
        print('PASS: full DQI salt='+repr(salt),flush=True)
        print('STAGE: full official chemistry salt='+repr(salt),flush=True)
        row=chem.verify(str(folder),salt=salt)
        assert row['status']=='PASS' and row['verified_shots']==78080
        cr.append(dict(salt=salt,result=row))
        print('PASS: full chemistry salt='+repr(salt),flush=True)
        (OUT/'fresh-results.json').write_text(json.dumps(dict(invsqrt=ir,dqi=dr,dfthcsos=cr),indent=2)+'\n',encoding='utf-8')
    print('FRESH_FULL_ALL_THREE_TASKS_PASS',flush=True)

if __name__=='__main__':main()
