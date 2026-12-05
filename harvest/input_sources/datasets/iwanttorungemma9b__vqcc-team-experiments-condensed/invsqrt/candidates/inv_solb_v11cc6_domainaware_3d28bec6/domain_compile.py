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



if __name__ == '__main__':
    src, dst, rep = sys.argv[1], sys.argv[2], sys.argv[3]
    parent = km.Circuit.from_file(src, format='kmb')
    rewritten, changes = rewrite(parent)
    cand = km.Circuit(rewritten)
    print('qubits', parent.num_qubits, cand.num_qubits, 'toffoli_like', parent.operation_statistics().num_toffoli_like, cand.operation_statistics().num_toffoli_like)
    cand.to_file(dst, format='kmb')
    json.dump(changes, open(rep, 'w'), indent=1)
    for c in changes: print(c)
