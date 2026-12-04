#!/usr/bin/env python3
"""Rewrite the 41 arbitrary (non-quarter-turn) Z_POW angles of a base invsqrt .kmx.

Only those 41 Z_POW lines change; every other line (and order) is copied
byte-for-byte.  The new angle values come from model_data.json's
`arbitrary_rotation_half_turns` list (41 entries, in rotation order).
"""
import argparse
from fractions import Fraction

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--base-kmx', required=True)
    ap.add_argument('--model-data', required=True)
    ap.add_argument('--out-kmx', required=True)
    args = ap.parse_args()

    import json
    model = json.load(open(args.model_data))
    new_angles = model['arbitrary_rotation_half_turns']
    assert len(new_angles) == 41, len(new_angles)

    with open(args.base_kmx) as f:
        lines = f.read().splitlines()

    r = 0
    out = []
    for line in lines:
        if 'Z_POW' in line:
            parts = line.split()
            try:
                if len(parts) == 3 and Fraction(parts[2]) % Fraction(1, 4) != 0:
                    parts[2] = str(new_angles[r])
                    out.append(' '.join(parts))
                    r += 1
                    continue
            except Exception:
                pass
        out.append(line)

    assert r == 41, f'only {r}/41 arbitrary Z_POW rotations found'
    with open(args.out_kmx, 'w') as f:
        f.write('\n'.join(out) + '\n')
    print(f'wrote {args.out_kmx} ({r} angles rewritten)')

if __name__ == '__main__':
    main()
