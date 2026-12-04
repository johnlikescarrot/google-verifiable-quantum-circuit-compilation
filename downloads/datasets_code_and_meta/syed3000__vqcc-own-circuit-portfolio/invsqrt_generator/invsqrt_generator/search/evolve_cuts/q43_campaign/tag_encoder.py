"""Cost fixed seed-decoder solutions against a shared affine encoder at both physical ports."""
import itertools
import json
import sys
import numpy as np
from expanded_tags import HERE, SEED
from shared import Basis


def parity(v, mask):
    return (np.bitwise_count(v & np.uint64(mask)) & 1).astype(np.uint8)


def unpackmask(m, pins):
    return sum(1 << p for j,p in enumerate(pins) if (m >> j) & 1)


def pack(a):
    return int.from_bytes(np.packbits(a, bitorder='little'),'little')


def common_space(a, good):
    x = np.arange(255)
    k = np.array([(21-(i.bit_length()-1))//2 for i in range(1,256)], np.uint64)
    inp = a['inlet'].copy()
    ret = a['inverse'][good.argmax(axis=0),x].copy()
    ret &= ~np.uint64((7<<22)|(1<<35))
    ret |= ((k & 7)<<22) | ((k>>3)<<35)
    inp |= np.uint64(1) << 42
    ret |= np.uint64(1) << 42
    # Original exponent flags and all unaffected seed information may be used.
    # The virtual end restores the actual flags before undoing the seed tag.
    aa = [pack((inp >> j) & 1) for j in range(43) if j not in {13,*SEED[:4]}]
    bb = [pack((ret >> j) & 1) for j in range(43) if j not in {34,*SEED[:4]}]
    # Also permit the three extra flag markers at no synthesis charge for this screen.
    for val in (8,9,10):
        aa.append(pack(k==val))
        bb.append(pack(k==val))
    basis, common = Basis(), Basis()
    for i,t in enumerate(aa):
        basis.insert(t,1<<i)
    n = len(aa)
    for i,t in enumerate(bb):
        coeff=basis.express(t)
        if coeff is None:
            basis.insert(t,1<<(n+i))
        else:
            signal=0
            for j,v in enumerate(aa):
                if (coeff>>j)&1: signal^=v
            common.insert(signal,0)
    features=[val for val,_ in common.data.values()]
    per_input=[sum(((b>>i)&1)<<j for j,b in enumerate(features)) for i in x.tolist()]
    return per_input,len(features),k


def run(floor):
    a=np.load(HERE/'expanded_tags.npz')
    good=a['restored'] & (a['margin'] > floor)
    labels=np.arange(255)<63
    static,n,k=common_space(a,good)
    cfg=json.loads((HERE/f'tag_exact_{floor}_pins.json').read_text())
    stream=(HERE/f'tag_exact_{floor}.sol').read_text()
    sels=[tuple(map(int,line.split())) for line in stream[:stream.rfind('\n')].splitlines()]
    tag=np.arange(32)[:,None]
    delta=tag ^ a['native'][None,:].astype(int)
    spans=sorted({tuple(sorted((0,u,v,u^v))) for u,v in itertools.combinations(range(1,16),2)})
    cosets=[[sorted({z^s for s in space}) for z in range(16) if z==min(z^s for s in space)] for space in spans]
    best_cost=None
    hist={}
    stats=dict(pairs=0, affine_consistent=0, two_direction_cosets_possible=0, three_direction_cosets_possible=0)
    passing=[]
    ref=np.arange(255)
    for row in sels:
        ad,ed,as_,es=map(int,row)
        masks=[unpackmask(d,c['dynamic']) ^ unpackmask(s,c['constant_on_tags'])
               for d,s,c in zip([ad,ed],[as_,es],cfg)]
        opts=good.copy()
        for name,mask in zip(['angular','inverse'],masks):
            label=labels ^ bool(mask>>42)
            opts &= parity(a[name],mask & ((1<<42)-1))==label[None,:]
        if not opts.any(axis=0).all():
            raise ValueError('decoder constraints mismatch')
        delta_opts=np.zeros(255,np.uint32)
        for t in range(32):
            delta_opts |= (opts[t].astype(np.uint32) << delta[t].astype(np.uint32))
        if np.any(delta_opts >> 16):
            raise ValueError('unchanged top seed bit assumption')
        delta_opts &= 65535
        # Each common truth-function basis element gets four independent output bits.
        # For any input, each parity fixed across its admissible deltas is an exact GF(2) constraint.
        relation=Basis()
        contradiction=False; independent=0
        for i in np.argsort(opts.sum(axis=0)).tolist():
            choices=int(delta_opts[i]);mask_x=static[i]
            for p in range(1,16):
                pos=sum(1<<j for j in range(16) if (j&p).bit_count()%2)
                intersection=choices&pos
                if intersection and intersection!=choices:continue
                coeff=sum(mask_x<<(j*n) for j in range(4) if (p>>j)&1)
                rhs=int(bool(intersection));old=relation.express(coeff)
                if old is not None:
                    if old!=rhs:
                        contradiction=True;break
                else:
                    independent+=1
                    relation.insert(coeff,rhs)
            if contradiction:break
        stats['affine_consistent']+=int(not contradiction)
        # Three-direction code means one invariant tag parity across an exponent class.
        def classfits(bmasks):
            return all(any(np.all(delta_opts[k==klass] & int(m)) for m in bmasks)
                       for klass in (7,8,9,10))
        three=[]
        for p in range(1,16):
            pos=sum(1<<j for j in range(16) if (j&p).bit_count()%2)
            if classfits([pos,65535^pos]):three.append(p)
        stats['three_direction_cosets_possible']+=bool(three)
        two=[]
        if three:
            for i,orbit in enumerate(cosets):
                if classfits([sum(1<<j for j in co) for co in orbit]):two.append(i)
        stats['two_direction_cosets_possible']+=bool(two)
        stats['pairs']+=1
        recodes=int(np.sum(~opts[a['native'].astype(int),ref]))
        hist[recodes]=hist.get(recodes,0)+1
        if best_cost is None or recodes<best_cost[0]:best_cost=(recodes,masks)
        if not contradiction or two:
            passing.append(dict(decoders=masks, two_direction_planes=two, three_direction_parities=three,
                                affine_consistent=not contradiction, independent_equations=independent))
    report=dict(floor=floor,shared_affine_input_rank=n,summary=stats,fewest_necessary_retags=best_cost,
                retained=passing,retag_histogram=hist)
    (HERE/f'tag_encoders_{floor}.json').write_text(json.dumps(report,indent=1)+'\n')
    print(n,stats,'fewest forced retags',best_cost,flush=True)


if __name__=='__main__':
    run(int(sys.argv[1]))
