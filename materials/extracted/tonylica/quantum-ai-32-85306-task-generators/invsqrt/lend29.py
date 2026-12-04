"""Transplant the Almond q29 un-add into a compatible inverse-square-root circuit."""
import argparse
import io
import re
from os.path import commonprefix
from pathlib import Path

import kickmix


BIT = re.compile(r'\bb\d+\b')


def read(path):
    stream = io.BytesIO()
    kickmix.Circuit.from_file(str(path), format='kmb').to_file(stream, format='kmx')
    return stream.getvalue().decode().splitlines()


def bits(lines):
    inputs, measured = [], []
    for line in lines:
        for bit in BIT.findall(line):
            if line.startswith('HMR '):
                measured.append(bit)
            elif bit not in measured and bit not in inputs:
                inputs.append(bit)
    return inputs, measured


def locate(lines, anchor):
    positions = [i for i in range(len(lines)) if lines[i:i+len(anchor)] == anchor]
    if len(positions) != 1:
        raise ValueError(f'Un-add boundary has {len(positions)} matches')
    return positions[0]


def transplant(base, donor, target):
    old, new, current = ([BIT.sub('b', line) for line in circuit] for circuit in (base, donor, target))
    start = len(commonprefix([old, new]))
    tail = len(commonprefix([old[::-1], new[::-1]]))
    stop = len(old)-tail
    left = locate(current, old[start-8:start+3])+8
    right = locate(current, old[stop:stop+16])
    block = donor[start:len(donor)-tail]
    donor_inputs, donor_measures = bits(block)
    target_inputs, _ = bits(target[left:right])
    mapping = dict(zip(donor_inputs, target_inputs, strict=True))
    first_free = max(int(bit[1:]) for line in target for bit in BIT.findall(line))+1
    mapping.update((bit, f'b{first_free+i}') for i, bit in enumerate(donor_measures))
    return target[:left] + [BIT.sub(lambda m: mapping[m[0]], line) for line in block] + target[right:]


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('base', 'donor', 'target', 'output'):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    lines = transplant(read(args.base), read(args.donor), read(args.target))
    text = io.BytesIO(('\n'.join(lines)+'\n').encode())
    kickmix.Circuit.from_file(text, format='kmx').to_file(str(args.output), format='kmb')
