"""Search for cheap seed encoders and two affine high-bit decoders simultaneously."""
import itertools
import json
import subprocess
import sys
import numpy as np
from tag_exact import HERE, prepare


def rank_orbits(floor):
    archive=np.load(HERE/'expanded_tags.npz')
    good=archive['restored'] & (archive['margin']>floor)
    exponent=(21-np.floor(np.log2(np.arange(1,256))).astype(int))//2
    delta=np.arange(32)[:,None] ^ archive['native'].astype(int)[None,:]
    planes=sorted({tuple(sorted((0,a,b,a^b))) for a,b in itertools.combinations(range(1,16),2)})
    planes += [tuple(j for j in range(16) if not (j&m).bit_count()%2) for m in range(1,16)]
    candidates=[]
    for space in planes:
        fits=[]
        marks=[z for z in range(16) if z==min(z^s for s in space)]
        for k in range(7,11):
            group=exponent==k
            goodk=[]
            for mark in marks:
                usable=good[:,group] & np.isin(delta[:,group]^mark,space)
                choices=usable.sum(axis=0)
                if choices.min()>0:
                    goodk.append((float(np.log(choices).sum()),mark))
            fits.append(goodk)
        for combination in itertools.product(*fits):
            capacity=sum(s for s,m in combination)
            marks=tuple(m for s,m in combination)
            candidates.append((capacity,space,marks))
    # Keep four choices from every representation dimension, then one per
    # distinct remaining subspace. Phase and cleanup must hold on either side.
    take=[]
    for width in (4,8):
        available=sorted((c for c in candidates if len(c[1])==width),reverse=True)
        for c in available[:6]:
            if c not in take:take.append(c)
        for space in {a[1] for a in available}:
            best=next(a for a in available if a[1]==space)
            if best not in take:take.append(best)
    return sorted(take,key=lambda x:(len(x[1]),-x[0]))


def run(floor):
    menu=rank_orbits(floor)
    results=[]
    for i,(capacity,space,marks) in enumerate(menu):
        title=f'orbit{i:03d}'
        suffix=f'tag_exact_{floor}_{title}'
        header=prepare(floor,(space,marks,title))
        infile=HERE/(suffix+'.bin')
        outfile=HERE/(suffix+'.sol')
        p=subprocess.run([HERE/'tag_exact_search',infile,outfile,'60'],text=True,capture_output=True,check=True)
        results.append(dict(space=space,marks=marks,capacity=capacity,header=header,search=p.stdout.strip(),
                            solutions=outfile.name if outfile.stat().st_size else None,encoding=title))
        if not outfile.stat().st_size:
            infile.unlink(); outfile.unlink()
            (HERE/(suffix+'_pins.json')).unlink()
        print(i,space,marks,p.stdout.strip(), flush=True)
        (HERE/'tag_restricted.json').write_text(json.dumps(results,indent=1)+'\n')


if __name__=='__main__':
    run(int(sys.argv[1]))
