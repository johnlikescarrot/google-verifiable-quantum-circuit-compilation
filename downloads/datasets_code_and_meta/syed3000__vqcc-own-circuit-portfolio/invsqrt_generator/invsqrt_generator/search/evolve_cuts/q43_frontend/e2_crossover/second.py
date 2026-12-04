"""Port expanding-window interpolation to the second native, phase-tapped coefficient copy."""
from expanding import *
sys.path.insert(0,str(HERE.parent/'root11_loader'))
from transport import linear
def snapshot_payment():
    aim=29595;fs=next(chart(p.q)for j,o,p in stream()if j==aim)
    fs={w:f for w,f in fs.items()if level(f)<=1};g=[(M,[])]+[(f,[w])for w,f in fs.items()]+[(f&h,[w,y])for (w,f),(y,h)in combinations(fs.items(),2)]
    out=[]
    for bit in range(2,7):
        want=int.from_bytes(np.packbits((A[np.arange(4096)>>6]>>bit&1).astype(np.uint8),bitorder='little').tobytes(),'little')
        p=linear([v for v,t in g],want);assert p is not None;ops=[]
        for k,(v,row)in enumerate(g):
            if not (p>>k)&1:continue
            ops.append('NEG' if not row else ('Z ' if len(row)==1 else 'CZ ')+' '.join(f'q{w}'for w in row))
        out+=['PUSH_CONDITION if b'+str(28010+bit-2)]+ops+['POP_CONDITION']
    return out
def build2(parent,dest):
    raw=parent.read_text().splitlines();base=locate(raw,24865,24884);end=locate(raw,25266,25278);target=locate(raw,29585,29601)+10
    d=[16,17,18,0,21,29,27,9];new={};old=oplines
    def setblock(l,h,g):
        new[l]=g
        for j in range(l+1,h+1):new[j]=[]
    new[24865]=[old[24864],'CX q35 q9','CX q18 q9']
    # q9 holds original A2 and q35 still holds original A7. The three-bit accumulator needs only one live carry.
    aa,ci,y0,y1,y2=28,33,16,17,18
    add=[f'CX q{aa} q{y0}',f'CX q{aa} q{ci}',f'CCX q{ci} q{y0} q{aa}',f'CCX q{aa} q{y1} q{y2}',f'CX q{aa} q{y1}',f'CCX q{ci} q{y0} q{aa}',f'CX q{aa} q{ci}',f'CX q{ci} q{y0}']
    frame=[f'CX q10 q{w}'for w in [y0,y1,y2]]
    clear=[old[24888]]+old[24890:24896]
    g=frame+add+frame+clear+['BIT_STORE0 b8002']+[f'BIT_STORE0 b{j}'for j in (190,189,188,187,186,185)]
    # Capture c3 for the fourth original carry's paid historical phase.
    s=9;v=18;sign=10;nxt=0;tmp=33
    mask=[f'CX q{sign} q{s}',f'CX q{sign} q{v}',f'X q{v}']
    g+=mask+[f'CCX q{s} q{v} q{tmp}']+mask[::-1]
    g+=['BIT_STORE0 b28019','BIT_INVERT b28019 if b366','PUSH_CONDITION if b365','BIT_INVERT b28019 if b367','POP_CONDITION','CX q10 q0','PUSH_CONDITION if b28019','CCZ q15 q33 q0','POP_CONDITION','CX q10 q0']
    g+=['HMR q9 b28010','CX q0 q9','CX q33 q0','CX q9 q33','CX q0 q33']
    setblock(24875,24933,g)
    intervals=[(24977,24999,25007),(25060,25068,25076),(25137,25151,25159),(25230,25232,25265)]
    for i,(lo,hi,after)in enumerate(intervals,1):
        w=i+3;sign=10+i;v=d[w-1];nxt=d[w];c=scan.parse_line(old[lo-1]).qs[0]
        h=[scan.parse_line(z)for z in old[lo-1:hi]if z.startswith('HMR')];assert h[0].qs[0]==c,(i,v,c,h)
        setblock(lo,hi,[f'CX q{c} q{v}',f'HMR q{c} b{h[0].bs[0]}']+[f'BIT_STORE0 b{op.bs[0]}'for op in h[1:]])
        # Above the active window q9 temporarily stores an original A_j. Both original sign flips are omitted during that interval.
        sel=next(j for j in range(lo-70,lo)if old[j-1]==f'CX q{sign} q9')
        new[sel]=[];snap=9;tmp=33
        if i==4:
            calc=['SWAP q9 q33','CX q35 q9'];snap=33
            fmask=[f'CX q{sign} q{snap}',f'CX q{sign} q{v}',f'X q{v}']
            calc+=fmask+[f'CCX q{snap} q{v} q{nxt}']+fmask[::-1]+[f'HMR q{snap} b{28010+i}']
        else:
            fmask=[f'CX q{sign} q{snap}',f'CX q{sign} q{v}',f'X q{v}']
            calc=[f'CX q{nxt} q{tmp}']+fmask+[f'CCX q{snap} q{v} q{nxt}']+fmask[::-1]+[f'HMR q{snap} b{28010+i}',f'SWAP q{tmp} q{snap}']
        assert old[after-1]==f'CX q{sign} q9'
        new[after]=calc
    regenerated=[s for j in range(24865,25266)for s in new.get(j,[old[j-1]])]
    assert raw[base:end]==old[24864:25265]
    raw[target:target]=snapshot_payment();raw[base:end]=regenerated
    dest.mkdir(exist_ok=True);kmx='\n'.join(raw)+'\n';(dest/'invsqrt.kmx').write_text(kmx);km.Circuit(kmx).to_file(str(dest/'invsqrt.kmb'),format='kmb')
    doc=dict(parent=hashlib.sha256(parent.with_suffix('.kmb').read_bytes()).hexdigest(),sha=hashlib.sha256((dest/'invsqrt.kmb').read_bytes()).hexdigest(),saved_qr='one parity guard preserves the original c4 * v5 sign',verified_windows=verify_windows())
    (dest/'build.json').write_text(json.dumps(doc,indent=2)+'\n');return doc
if __name__=='__main__':
    parent=HERE/'expanding_first/invsqrt.kmx';dest=HERE/'expanding_both';print(build2(parent,dest),flush=True);smoke(parent,dest,8192)
