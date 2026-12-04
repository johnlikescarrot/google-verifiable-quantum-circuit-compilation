"""Lower all Fredkin gates to CX–CCX–CX in KMB v2, preserving inline guards."""
from pathlib import Path
import struct
import numpy as np


def lower(src, dst):
    with Path(src).open('rb') as stream:
        header = bytearray(stream.read(104)); packets = []
        if header[:16] != bytes.fromhex('d750c7d5c329d326e3cc9f6834f2b8bf') or int.from_bytes(header[16:20], 'little') != 2:
            raise ValueError('Expected KMB version 2')
        while pair := stream.read(16):
            tag, size = struct.unpack('<QQ', pair); packets.append((tag, size, stream.tell())); stream.seek(size, 1)
    cols = {tag: np.memmap(src, mode='r', dtype='u1' if tag == 1 else '<u4', offset=pos, shape=(size if tag == 1 else size // 4,))
            for tag, size, pos in packets if 1 <= tag <= 9 and size}
    ops = cols[1]; chunk = 1<<20
    unguarded = guarded = 0
    for start in range(0, len(ops), chunk):
        block = ops[start:start+chunk]
        unguarded += int(np.count_nonzero(block == 0x32)); guarded += int(np.count_nonzero(block == 0xb2))
    total = unguarded + guarded
    counts = list(struct.unpack_from('<9Q',header,32));counts[0] += 2*total; counts[2] += 2*total; counts[5] += 2*guarded
    struct.pack_into('<9Q', header, 32, *counts)
    new = {}
    with Path(src).open('rb') as source, Path(dst).open('xb') as target:
        target.write(header)
        for tag, size, offset in packets:
            amount = size + ({1:2*total,5:8*total,6:8*total,9:8*guarded}.get(tag,0))
            target.write(struct.pack('<QQ',tag,amount)); pos=target.tell()
            if tag in (1,2,3,4,5,6,9):
                if amount:
                    new[tag] = (pos,amount)
                target.seek(amount,1)
            else:
                source.seek(offset)
                while size:
                    data=source.read(min(1<<20,size));target.write(data);size-=len(data)
        target.truncate()
    out={tag:np.memmap(dst,mode='r+',dtype='u1' if tag==1 else '<u4',offset=pos,shape=(amount if tag==1 else amount//4,)) for tag,(pos,amount) in new.items()}
    r2=r3=rc=w2=wc=wo=0
    for start in range(0,len(ops),chunk):
        code=np.asarray(ops[start:start+chunk]); fred=(code&127)==0x32; changes=int(fred.sum()); nr=len(code)
        has2=(code>>4&3)==2; has3=(code>>4&3)==3; hasc=(code&128)!=0; n2=int(has2.sum());n3=int(has3.sum());nc=int(hasc.sum())
        if changes:
            ends=np.arange(nr)+2*np.cumsum(fred,dtype=int); mids=ends[fred]-1
            out[1][wo+ends]=code; out[1][wo+mids]=(code[fred]&128)|0x31
            out[1][wo+mids-1]=(code[fred]&128)|0x21;out[1][wo+mids+1]=(code[fred]&128)|0x21
            order=has2|fred; sparse=fred[order]; j=np.arange(n2+changes)+np.cumsum(sparse,dtype=int); new_ends=j[sparse]; new_old=j[~sparse]
            g3=fred[has3]; left=cols[3][r3:r3+n3]; right=cols[4][r3:r3+n3]
            out[2][r3:r3+n3]=cols[2][r3:r3+n3];out[3][r3:r3+n3]=np.where(g3,right,left);out[4][r3:r3+n3]=np.where(g3,left,right)
            for tag,fvalues in [(5,left[g3]),(6,right[g3])]:
                out[tag][w2+new_old]=cols[tag][r2:r2+n2];out[tag][w2+new_ends]=fvalues;out[tag][w2+new_ends-1]=fvalues
            cg=fred[hasc]; cextra=2*int(cg.sum())
            if nc:out[9][wc:wc+nc+cextra]=np.repeat(cols[9][rc:rc+nc],1+2*cg)
        else:
            out[1][wo:wo+nr]=code; cextra=0
            for tag in (2,3,4):out[tag][r3:r3+n3]=cols[tag][r3:r3+n3]
            for tag in (5,6):out[tag][w2:w2+n2]=cols[tag][r2:r2+n2]
            if nc:out[9][wc:wc+nc]=cols[9][rc:rc+nc]
        r2+=n2;r3+=n3;rc+=nc;wo+=nr+2*changes;w2+=n2+2*changes;wc+=nc+cextra
    for column in out.values():column.flush()
    return {'lowered_fredkin':total,'inline_guarded_fredkin':guarded,'num_ops':wo}

if __name__=='__main__':
    import sys
    print(lower(sys.argv[1],sys.argv[2]))
