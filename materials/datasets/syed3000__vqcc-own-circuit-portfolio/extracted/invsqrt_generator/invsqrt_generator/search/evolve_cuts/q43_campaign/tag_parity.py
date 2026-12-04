"""Encode the physically qualified exponent sectors for two affine decoder searches."""
from pathlib import Path
import struct
import sys
import numpy as np
from expanded_tags import HERE


def export():
    a = np.load(HERE/'expanded_tags.npz')
    # Do not park parity on any wire the physical decoder already borrows/rewrites.
    skip = [{0,9,21,22,23,24,25}, {13,19,22,23,24,26,34,35}]
    pinsets = []
    blocks = []
    powers = np.uint32(1) << np.arange(32, dtype=np.uint32)[:, None]
    def column(x):
        return np.sum(x.astype(np.uint32)*powers, axis=0, dtype=np.uint32)
    good = column(a['eligible'])
    for k, name in enumerate(('angular','inverse')):
        selected, rows = [], []
        for j in range(42):
            tt = column((a[name] >> j) & 1)
            if j in skip[k] or np.all((tt & good)==0) or np.all((tt & good)==good):
                continue
            selected.append(j)
            rows.append(tt)
        selected.append(42)
        rows.append(np.full(255, 0xffffffff, dtype=np.uint32))
        pinsets.append(selected)
        blocks.append(np.stack(rows).astype('<u4'))
    with (HERE/'tag_parity_input.bin').open('wb') as f:
        f.write(struct.pack('<III', len(good), len(blocks[0]), len(blocks[1])))
        f.write(good.astype('<u4').tobytes())
        f.write(a['native'].astype('u1').tobytes())
        for rows in blocks:
            f.write(rows.tobytes())
    import json
    (HERE/'tag_parity_pins.json').write_text(json.dumps(pinsets))
    print('eligible physical parity pins', list(map(len, pinsets)), flush=True)


if __name__ == '__main__':
    export()
