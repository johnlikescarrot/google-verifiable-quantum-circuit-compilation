"""Split tag-sensitive qubits from the affine functions constant on each input's allowed seeds."""
import json
import struct
import sys
import numpy as np
from expanded_tags import HERE
from shared import Basis


def prepare(floor, restriction=None):
    archive = np.load(HERE/'expanded_tags.npz')
    good = archive['restored'] & (archive['margin'] > floor)
    suffix=str(floor)
    if restriction is not None:
        code, shifts, title=restriction
        x=np.arange(1,256,dtype=int)
        true_k=(21-np.floor(np.log2(x)).astype(int))//2
        delta=np.arange(32)[:,None] ^ archive['native'].astype(int)[None,:]
        adjusted=delta ^ np.asarray(shifts,dtype=int)[true_k-7][None,:]
        good &= np.isin(adjusted,code)
        suffix += '_'+title
    if not good.any(axis=0).all():
        raise ValueError('unavailable seed for an input')
    refseed = good.argmax(axis=0)
    pins = json.loads((HERE/'tag_parity_pins.json').read_text())
    rows = []
    cols = []
    for name, ps in zip(('angular','inverse'), pins):
        tab = archive[name]
        ref = tab[refseed, np.arange(255)]
        dyn, fixed = [], []
        static_basis = Basis()
        allchars = np.zeros(255, dtype=np.uint64)
        delta = (tab ^ ref[None, :])[good]
        for j in ps:
            if j < 42 and np.any((delta >> j) & 1):
                dyn.append(j)
                continue
            col = ((ref>>j) & 1) if j<42 else np.ones(255, np.uint64)
            raw = int.from_bytes(np.packbits(col, bitorder='little'),'little')
            if static_basis.express(raw) is None:
                static_basis.insert(raw, 1 << j)
                allchars |= col << len(fixed)
                fixed.append(j)
        vals = sum(((tab >> j) & 1) << i for i, j in enumerate(dyn))
        rows.append((allchars, vals.astype(np.uint16)))
        cols.append(dict(dynamic=dyn, constant_on_tags=fixed))
    header = [255, len(cols[0]['dynamic']), len(cols[1]['dynamic']),
              len(cols[0]['constant_on_tags']), len(cols[1]['constant_on_tags'])]
    with (HERE/f'tag_exact_{suffix}.bin').open('wb') as f:
        f.write(struct.pack('<5I', *header))
        for cs, vals in rows:
            f.write(cs.astype('<u8').tobytes())
            f.write(vals.T.astype('<u2').tobytes())
        valid_bits = np.sum(good.astype(np.uint32) << np.arange(32,dtype=np.uint32)[:,None], axis=0,dtype=np.uint32)
        f.write(valid_bits.astype('<u4').tobytes())
    (HERE/f'tag_exact_{suffix}_pins.json').write_text(json.dumps(cols))
    return header


if __name__ == '__main__':
    print(prepare(int(sys.argv[1])))
