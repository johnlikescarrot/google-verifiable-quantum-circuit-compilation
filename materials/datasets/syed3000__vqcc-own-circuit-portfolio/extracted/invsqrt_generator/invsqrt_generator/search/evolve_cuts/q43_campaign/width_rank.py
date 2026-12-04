"""Find the actual circuit stages that force a full-rank affine encoding."""
from collections import Counter
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parents[1]/'fusion3_reduced_anchor/kit_release/kit/pro5_src'),
              str(HERE.parents[1]/'fusion3_reduced_anchor/kit_release/kit/pro5_src/own'),
              str(HERE.parent)]
from scan import parse_line
from phase_windows import Packed, samples


def rank(words, constant):
    piv={constant.bit_length():constant}
    for value in words:
        while value:
            k=value.bit_length()
            if k not in piv:
                piv[k]=value
                break
            value^=piv[k]
    return len(piv)-1


class SameTranscript:
    def __init__(self, random, bits, zero):
        self.random=random
        self.bits=bits
        self.zero=zero

    def getrandbits(self,n):
        return self.bits if not self.zero and self.random.getrandbits(1) else 0


def run(circuit, width, tag, prefix_n=4096):
    path=HERE.parent/circuit/'invsqrt.kmx'
    lines=path.read_text().splitlines()
    xs=samples(prefix_n,389142)
    sims=[Packed(xs,17723),Packed(xs,17723),Packed(xs,17723)]
    for i in (1,2):
        sims[i].rng=SameTranscript(sims[i].rng,sims[i].ones,i==2)
    modes=['independent','shared','all_zero']
    ranges=[[] for _ in sims];counts=[Counter() for _ in sims]
    for i,line in enumerate(lines):
        o=parse_line(line)
        if o is None:
            continue
        for j,sim in enumerate(sims):
            sim.step(o)
            # Every deterministic affine gate is invertible. HMR, a data-dependent
            # nonlinear operation or classically selected affine update may change rank.
            if o.name not in {'HMR','CCX','CSWAP'} and not (
                j==0 and (o.cond is not None or len(sim.g)>1) and o.name in {'X','CX','SWAP'}
            ):
                continue
            r=rank(sim.q[:width],sim.ones)
            counts[j][r]+=1
            if not ranges[j] or ranges[j][-1][2]!=r:
                ranges[j].append([i,i,r])
            else:
                ranges[j][-1][1]=i
    result={}
    for tag_,groups,count in zip(modes,ranges,counts):
        mx=max(count)
        tops=[(b-a+1,a,b) for a,b,v in groups if v==mx]
        result[tag_]=dict(rank_histogram=dict(sorted(count.items())),maximum=mx,
                          maximum_visits=count[mx],maximum_spans=len(tops),
                          widest_saturated_windows=sorted(tops,reverse=True)[:18],ranges=groups)
        print(tag_,mx,count[mx],len(tops),sorted(tops,reverse=True)[:7],flush=True)
    report=dict(parent=circuit,width=width,inputs=len(xs),fixed_transcripts=2,observations=result)
    (HERE/f'width_rank_{tag}.json').write_text(json.dumps(report,separators=(',',':'))+'\n')


if __name__=='__main__':
    run(sys.argv[1],int(sys.argv[2]),sys.argv[3])
