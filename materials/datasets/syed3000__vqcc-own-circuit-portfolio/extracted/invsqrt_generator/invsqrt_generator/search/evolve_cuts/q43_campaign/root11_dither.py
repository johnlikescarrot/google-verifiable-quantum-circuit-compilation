"""Fit one shared low-bit interpolation correction, with an enable bit per table row."""
import json
import sys
import numpy as np
from root11_compact import HERE, interpolation


def run(name, cbits, rows, seedoff, style='xor'):
    ar=np.load(HERE/f'root11_choices_{name}.npz')
    nominal=ar['nominal']; valid=ar['valid']
    valid=valid.any(axis=2) if seedoff==9 else valid[:,:,seedoff+3]
    rad=(valid.shape[1]-1)//2; span=2048//rows
    fs=interpolation(rows,cbits,'bounded')
    r=np.arange(span)
    ids=np.arange(2*span)
    pat=(((np.bitwise_count((ids[:,None]&r[None,:]).astype(np.uint16)) & 1) ^ (ids[:,None]//span))).astype(np.int16).T
    results=[]; around=np.arange(-5,6)
    tables=np.zeros((len(ids),rows,4),int)
    cscore=np.zeros((rows,len(ids)),np.int16)
    for addr in range(rows):
        v=addr*span+r
        ac=np.rint((nominal[None,v]-fs).mean(axis=1)).astype(int)
        values=fs[:,None,:]+ac[:,None,None]+around[None,:,None]
        def accepted(c):
            d=c-nominal[None,None,v]
            return ((abs(d)<=rad)&valid[v[None,None,:],np.clip(d+rad,0,2*rad)]).reshape(-1,span).astype(np.int16)
        old=accepted(values)
        count=old.sum(axis=1)
        best0=int(np.argmax(count))
        modes=[(0,np.full(len(ids),best0),np.full(len(ids),count[best0]))]
        changes=[(1,values^1)] if style=='xor' else [(s,values+s) for s in (-1,1)]
        for sign,var in changes:
            raw=count[:,None]+(accepted(var)-old)@pat
            bests=raw.argmax(axis=0)
            modes.append((sign,bests,raw[bests,np.arange(len(ids))]))
        for idx in range(len(ids)):
            active,positions,counts=max(modes,key=lambda p:p[2][idx])
            best=positions[idx]
            mi,ai=np.unravel_index(best,values.shape[:2])
            good=int(counts[idx])
            tables[idx,addr]=[ac[mi]+around[ai],mi,active,span-good]
            cscore[addr,idx]=span-good
    ranking=sorted(range(len(ids)),key=lambda j:(int(cscore[:,j].sum()),int(np.count_nonzero(tables[j,:,2])),j.bit_count()))
    for j in ranking[:8]:
        results.append(dict(parity=j,missing=int(cscore[:,j].sum()),missing_bins=int(np.count_nonzero(cscore[:,j])),
                            enabled=int(np.count_nonzero(tables[j,:,2]))))
    best=ranking[0]
    mixed=np.argmin(cscore,axis=1)
    report=dict(model=name,rows=rows,seed_offset=seedoff,mask_menu=results,mixed_mask_missing=int(cscore.min(axis=1).sum()),
                best=best,best_table=tables[best].tolist(),mixed_masks=mixed.tolist(),mixed_table=tables[mixed,np.arange(rows)].tolist())
    title=f'root11_dither_{name}_a{rows}_s{seedoff}'+('' if style=='xor' else '_'+style)+'.json'
    (HERE/title).write_text(json.dumps(report,indent=1)+'\n')
    print(name,rows,seedoff,results[0],'per-bin masks missing',report['mixed_mask_missing'],flush=True)


if __name__=='__main__':
    run(sys.argv[1],*map(int,sys.argv[2:5]),*(sys.argv[5:]))
