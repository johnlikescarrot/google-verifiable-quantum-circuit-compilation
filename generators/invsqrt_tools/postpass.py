#!/usr/bin/env python3
import json


def _ccx(a, b, t, wires, constant, fresh_bit):
    wires = list(wires)
    if t not in wires:
        out = [f'CX {w} {t}' for w in wires]
        if constant:
            out.append(f'X {t}')
        return out, False
    rest = [w for w in wires if w != t]
    affine = [f'CX {w} {t}' for w in rest] + ([f'X {t}'] if constant else [])
    return affine + [f'HMR {t} {fresh_bit}', f'CZ {a} {b} if {fresh_bit}'] + affine, True


def apply_rewrites(text, records):
    lines = text.split('\n')
    used = set()
    for line in lines:
        for token in line.split():
            if token.startswith('b') and token[1:].isdigit():
                used.add(int(token[1:]))
    next_bit = max(used) + 1 if used else 0
    applied = []
    for record in sorted(records, key=lambda r: r['line']):
        index = record['line'] - 1
        tokens = lines[index].split()
        kind, arguments = tokens[0], tokens[1:]
        assert kind == record['kind'] and arguments == list(record['args']), (record, lines[index])
        wires, constant = list(record['relation_wires']), int(record['relation_constant'])
        fresh = f'b{next_bit}'
        if kind == 'CCX':
            a, b, t = arguments
            assert record['product'] == 'ab'
            new, used_bit = _ccx(a, b, t, wires, constant, fresh)
        elif kind == 'CSWAP':
            c, x, y = arguments
            assert record['product'] == 'c(x^y)'
            moved = set(wires)
            if x in moved:
                moved ^= {y}
            ordered = [w for w in wires if w in moved] + sorted(moved - set(wires))
            middle, used_bit = _ccx(c, x, y, ordered, constant, fresh)
            new = [f'CX {y} {x}'] + middle + [f'CX {y} {x}']
        elif kind == 'CCZ':
            pair = record['product']
            names = dict(zip('abc', arguments))
            third = names[({'a', 'b', 'c'} - set(pair)).pop()]
            new = [(f'Z {third}' if w == third else f'CZ {w} {third}') for w in wires]
            if constant:
                new.append(f'Z {third}')
            used_bit = False
        else:
            raise AssertionError(kind)
        if used_bit:
            next_bit += 1
        lines[index] = '\n'.join(new) if new else '# removed ' + lines[index]
        applied.append(dict(line=record['line'], op=record.get('op'), old=' '.join(tokens), new=new,
                            stage=record.get('stage'), active=record.get('active', 1.0)))
    out = '\n'.join(line for line in lines if not line.startswith('# removed '))
    return out, dict(applied=len(applied), expected_toffoli_saving=sum(a['active'] for a in applied),
                     rewrites=applied)


if __name__ == '__main__':
    import argparse
    from pathlib import Path
    ap = argparse.ArgumentParser()
    ap.add_argument('kmx', type=Path); ap.add_argument('records', type=Path); ap.add_argument('--out', type=Path, required=True)
    args = ap.parse_args()
    records = json.loads(args.records.read_text())
    records = records['findings'] if isinstance(records, dict) else records
    text, report = apply_rewrites(args.kmx.read_text(), records)
    args.out.write_text(text)
    print(json.dumps({k: v for k, v in report.items() if k != 'rewrites'}))
