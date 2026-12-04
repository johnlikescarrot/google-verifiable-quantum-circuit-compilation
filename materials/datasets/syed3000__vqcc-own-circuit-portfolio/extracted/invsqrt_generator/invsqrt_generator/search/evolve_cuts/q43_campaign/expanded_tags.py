"""Capture every 5-bit seed for both sides of the folded k=7 exponent sector."""
from pathlib import Path
import hashlib
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'q43_pair'))
from q42_atlas import SRC, SEED, fields, km, snap, unpack, word, write


def build(rng):
    lines = SRC.read_text().splitlines()
    x = np.tile(np.arange(1, 256, dtype=np.uint64), 32)
    tag = np.repeat(np.arange(32, dtype=np.uint64), 255)
    k = np.array([(21-(i.bit_length()-1))//2 for i in range(1,256)], dtype=np.uint64)
    k = np.tile(k, 32)
    z = km.Simulator(len(x), seed=rng)
    write(z, list(range(22)), fields(x))
    def run(i, j):
        z.do(km.Circuit('\n'.join(lines[i:j])))
    run(0, 3916)
    inlet = snap(z)
    native = word(inlet, SEED)
    write(z, SEED, unpack(tag, range(5)))
    folded = unpack(np.full(len(x), 7, dtype=np.uint64), range(4))
    actual = unpack(k, range(4))
    write(z, [22,23,24,25], folded)
    run(4105, 8851)
    angular = snap(z)
    write(z, [22,23,24,9], actual)
    run(9780, 10743)
    write(z, [22,23,24,9], folded)
    run(10755, 29429)
    inverse = snap(z)
    seed_restored = word(inverse, SEED) == tag
    write(z, SEED, unpack(native, range(5)))
    write(z, [22,23,24,35], actual)
    run(30469, len(lines))
    restored = (snap(z) == x) & seed_restored
    phases = np.array([float(z.read_shot_phase(i))/2 for i in range(len(x))], dtype=np.longdouble)
    ref = 1/np.sqrt(x.astype(np.longdouble))
    err = phases-ref
    error = np.abs(err-np.rint(err))
    margin = (np.ldexp(ref,-24)-error)*2**64
    return dict(angular=angular.reshape(32,255), inverse=inverse.reshape(32,255),
                inlet=inlet[:255], native=native[:255], margin=margin.reshape(32,255).astype(float),
                restored=restored.reshape(32,255))


if __name__ == '__main__':
    a, b = build(23719), build(81119)
    for key in ('angular','inverse','inlet','native'):
        if not np.array_equal(a[key], b[key]):
            raise ValueError('transcript-sensitive port '+key)
    a['restored'] &= b['restored']
    a['margin'] = np.minimum(a['margin'], b['margin'])
    a['eligible'] = a['restored'] & (a['margin']>0)
    a['parent_text_sha'] = hashlib.sha256(SRC.read_bytes()).hexdigest()
    np.savez_compressed(HERE/'expanded_tags.npz', **a)
    print('8,160 physical injections at two measurement seeds; valid options per input',
          np.unique(a['eligible'].sum(axis=0), return_counts=True), flush=True)
