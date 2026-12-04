"""Compile the signed five-row root-11 coefficient with a consuming residual word."""
import json
from pathlib import Path
import re
import sys
import numpy as np
import kickmix as km

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
CAMPAIGN=ROOT/'fusion43_cuts/q43_campaign'
sys.path.insert(0,str(CAMPAIGN))
from root11_native_cost import keep_local
sys.addaudithook(keep_local)
sys.path.insert(0,str(ROOT/'fusion3_reduced_anchor/reference_build/incumbent_sources/frozen_source/fusion'))
import precision_sensitivity as ps
variant,_,_=ps.ra.load_everything()
native=variant.install()['lifecycle'].baseline
from branch_prover import generated_text
from fourier_resource_expectation import exact_expectation
sys.path[:0]=[str(ROOT/'overnight'),str(ROOT/'overnight/direct')]
from lookup import lookup
from erase_lookup import erase_lookup
from narrow_qrom import Tape

def counted(lines):
    return sum(s.startswith(('CCX ','CSWAP ','CCZ '))for s in lines),len(lines)

def rom(table,addr,word,sp,erase=False):
    table=list(map(int,table));choices=[]
    def tryit(fn):
        try:choices.append(fn())
        except (ValueError,IndexError,AssertionError):pass
    if erase:tryit(lambda:erase_lookup(table,addr,word,sp,32))
    else:
        for low in (1,2,3):tryit(lambda:lookup(table,addr,word,sp,low,32))
    def tape():
        b=Tape();(b.unlookup if erase else b.lookup)(table,addr,word,sp);return b.lines
    tryit(tape)
    if not erase and len(addr)==6 and len(sp)>=3:
        # Prefix and three-bit residual monomials are never live simultaneously at full depth.
        t=Tape();c,u,v=sp[:3]
        for z in range(8):
            flips=[w for j,w in enumerate(addr[3:])if not (z>>j)&1]
            for w in flips:t.g('X',w)
            t.g('CCX',addr[3],addr[4],u);t.g('CCX',u,addr[5],c);t.erase(addr[3],addr[4],u)
            for w in flips:t.g('X',w)
            cf=table[8*z:8*z+8]
            for k in range(3):
                for j in range(8):
                    if j>>k&1:cf[j]^=cf[j^(1<<k)]
            for mask,col in enumerate(cf):
                dest=[w for j,w in enumerate(word)if col>>j&1]
                if not dest:continue
                if not mask:
                    for w in dest:t.g('CX',c,w)
                    continue
                factors=[w for j,w in enumerate(addr[:3])if mask>>j&1]
                stage=[]
                while len(factors)>1:
                    a1,b1=factors[:2];new=[u,v][len(stage)]
                    t.g('CCX',a1,b1,new);stage.append((a1,b1,new));factors=[new]+factors[2:]
                for w in dest[1:]:t.g('CX',dest[0],w)
                t.g('CCX',c,factors[0],dest[0])
                for w in dest[1:]:t.g('CX',dest[0],w)
                for a1,b1,nw in stage[::-1]:t.erase(a1,b1,nw)
            for w in flips:t.g('X',w)
            t.g('CCX',addr[3],addr[4],u);t.erase(u,addr[5],c);t.erase(addr[3],addr[4],u)
            for w in flips:t.g('X',w)
        choices.append(t.lines)
    if not choices:raise ValueError(('insufficient ROM scratch',len(addr),len(word),len(sp)))
    return min(choices,key=counted)

def gates(name,ws):
    return [name+' '+' '.join(f'q{w}'for w in row)for row in ws]
def add_pair(src,dst,carry,occupied,cap,cbase):
    slots=list(dict.fromkeys(occupied));missing=sorted(set(range(cap))-set(slots));phys=slots+missing
    idx={w:j for j,w in enumerate(phys)}
    b=km.CircuitBuilder();b.set_max_qubits(cap);q=list(b.alloc_qubits(len(slots)))
    v=lambda ws:[q[idx[w]]for w in ws]
    ar=native.ar;kw={'carry_in':q[idx[carry]] if carry is not None else False}
    debt=ar.forward_add(b,v(src),v(dst),**kw);ft=generated_text(b.finish_circuit())
    dirty=[w for w in slots if w not in dst+src+[carry]]
    ar.inverse_add(b,v(src),v(dst),debt,dirty_wires=v(dirty),**kw);rt=generated_text(b.finish_circuit());assert rt.startswith(ft)
    def remap(tt):
        def label(m):
            i=int(m[2]);return 'q'+str(phys[i]) if m[1]=='q' else 'b'+str(cbase+i)
        return re.sub(r'\b([qb])(\d+)\b',label,tt).splitlines()
    return remap(ft),remap(rt[len(ft):])

def single_shift(row,s,r,carry):
    d=4-row
    if d:
        pre=gates('CX',[(s[d],s[d-1])]);a=s[d-1]
        return (pre+gates('CCX',[(r,a,carry)])+pre+gates('CX',[(s[d],carry)]),
          gates('CX',[(s[d],carry)])+pre+[f'HMR q{carry} b29',f'CZ q{r} q{a} if b29']+pre)
    pre=gates('X',[(r,)])
    return pre+gates('CCX',[(r,s[0],carry)])+pre,pre+[f'HMR q{carry} b29',f'CZ q{r} q{s[0]} if b29']+pre

def compile_c(cap=43,chunk=4):
    lookup_data=np.load(CAMPAIGN/'root11_64_chart.npz');T=lookup_data['table']
    v=list(range(11,22));r=v[:5];a=v[5:];raw=list(range(26))
    low=list(range(26,30));s=list(range(30,38));spec=38;carry=39;W=low+r;full=set(range(cap))
    f=[];rev=[];ledger=[]
    def append_pair(title,p,m):
        f.extend(p);rev.append(m);ledger.append((title,counted(p)[0],counted(m)[0]))
    table=(T[:,1]|((T[:,2]!=0).astype(int)<<8)).tolist()
    owned=raw+low+s+[spec];free=sorted(full-set(owned))
    # Initially the low seed wires are also clean and free to serve as temporary lookup storage.
    fload=rom(table,a,s+[spec],free+low);uload=rom(table,a,s+[spec],free+low,True)
    if chunk in (-2,-3):
        from transport import source_loader,columns
        fload=min((fload,source_loader(a,s+[spec],columns(table,9),free+low)),key=counted)
    append_pair('load slope and exceptional-row flag',fload,uload)
    # Default bias is -1. In rows 55 and 60 the seed is -r0, exactly incorporating the parity correction.
    init=gates('X',[(j,) for j in low])+gates('X',[(r[0],)])+gates('CCX',[(spec,r[0],low[0])])+gates('X',[(r[0],)])
    for q in low[1:]:init+=gates('CX',[(low[0],q)])+gates('X',[(q,)])
    append_pair('initialize biased seed',init,init[::-1])
    for i,sign in enumerate(r):
        d=4-i;dst=W[:4+i];src=s[d+1:];p,m=single_shift(i,s,sign,carry)
        af,au=add_pair(src,dst,carry,owned+[carry],cap,100*(i+1))
        frame=gates('CX',[(sign,q)for q in dst])
        append_pair('signed slope row '+str(i),p+frame+af+frame+m,p+frame+au+frame+m)
    if chunk in (-1,-2,-3):
        from transport import columns,transition
        bank=s+[spec];y=W+bank[:5];ov=39
        flip=gates('X',[(W[-1],)])
        append_pair('bias signed nine-bit F by 256',flip,flip)
        intercept=T[:,0]+1-(T[:,2]!=0).astype(int)-256
        alow=list(map(int,intercept&511));hi=list(map(int,intercept>>9))
        scratch=sorted(full-set(raw+low+bank))[:3]
        tr,pr1=transition(a,bank,columns(table,9),columns(alow,9),scratch=scratch)
        append_pair('transport slope to low intercept',tr,tr[::-1])
        busy=raw+low+bank+[ov];ff,uu=add_pair(bank,W+[ov],None,busy,cap,900);append_pair('nine-bit low intercept and overflow',ff,uu)
        high5=columns(hi,5);desired=high5+[0]*4
        scratch=sorted(full-set(busy))[:3]
        th,pr2=transition(a,bank,columns(alow,9),desired,scratch=scratch)
        append_pair('transport low intercept to upper intercept',th,th[::-1])
        top=bank[:5];keep=bank[5]
        wbit=gates('CX',[(top[0],keep)]);append_pair('copy high carry witness',wbit,wbit)
        busy=raw+low+top+[ov,keep];ff,uu=add_pair([],top,ov,busy,cap,1000);append_pair('carry into high intercept',ff,uu)
        zero=gates('CX',[(keep,ov),(top[0],ov)]);append_pair('erase overflow from adjacent high bit',zero,zero[::-1])
        pool=sorted(full-set(raw+low+top+[keep]));above=np.array(hi)
        if chunk==-3:
            from witness import synth_witness
            er,ld=synth_witness(a,y,keep,pool,lookup_data['coefficients'],intercept)
        else:er,ld=rom(above&1,a,[keep],pool,True),rom(above&1,a,[keep],pool)
        append_pair('retire high-bit witness',er,ld)
        inv=[s for part in rev[::-1]for s in part];return f,inv,dict(v=v,r=r,address=a,C=y,h=list(range(11)),k=list(range(22,26)),ledger=ledger,cap=cap,transports=[pr1,pr2])
    # Clear the full slope word and flag before materializing the high coefficient bits.
    e=rom(table,a,s+[spec],free,True);load=rom(table,a,s+[spec],free)
    append_pair('temporarily erase slope and exceptional-row flag',e,load)
    append_pair('bias signed nine-bit F by 256',gates('X',[(W[-1],)]),gates('X',[(W[-1],)]))
    intercept=T[:,0]+1-(T[:,2]!=0).astype(int)-256
    if chunk==0:
        top=list(range(30,35));y=W+top;bank=list(range(30,39));ov=39
        alow=intercept&511;pool=sorted(full-set(raw+low+bank))
        append_pair('load whole nine-bit low intercept',rom(alow,a,bank,pool),rom(alow,a,bank,pool,True))
        busy=raw+low+bank+[ov];ff,uu=add_pair(bank,W+[ov],None,busy,cap,900);append_pair('ten-bit low add with overflow',ff,uu)
        pool=sorted(full-set(busy));append_pair('erase whole low intercept',rom(alow,a,bank,pool,True),rom(alow,a,bank,pool))
        above=intercept>>9;busy=raw+low+top+[ov];pool=sorted(full-set(busy));keep=pool[0];pool=pool[1:]
        loadhi=above|((above&1)<<5)
        append_pair('load upper intercept and bit-zero witness',rom(loadhi,a,top+[keep],pool),rom(loadhi,a,top+[keep],pool,True))
        busy+=[keep];ff,uu=add_pair([],top,ov,busy,cap,1000);append_pair('carry into high intercept',ff,uu)
        zero=gates('CX',[(keep,ov),(top[0],ov)]);append_pair('erase overflow from adjacent high bit',zero,zero[::-1])
        append_pair('retire high-bit witness',rom(above&1,a,[keep],pool+[ov],True),rom(above&1,a,[keep],pool+[ov]))
        inv=[s for part in rev[::-1]for s in part];return f,inv,dict(v=v,r=r,address=a,C=y,h=list(range(11)),k=list(range(22,26)),ledger=ledger,cap=cap)
    top=list(range(30,35));y=W+top;bank=list(range(35,35+chunk))
    afree=sorted(full-set(raw+low+top+bank));sub1=list(map(int,intercept>>9|((intercept&((1<<chunk)-1))<<5)))
    append_pair('load upper intercept and first limb',rom(sub1,a,top+bank,afree),rom(sub1,a,top+bank,afree,True))
    assert len(set(raw+low+top+bank))==len(raw+low+top+bank)
    ff,uu=add_pair(bank,y,None,raw+low+top+bank,cap,900)
    append_pair('lower intercept add',ff,uu)
    sublo=list(map(int,intercept&((1<<chunk)-1)));append_pair('erase first intercept limb',rom(sublo,a,bank,afree,True),rom(sublo,a,bank,afree))
    rest=9-chunk;bank2=list(range(35,35+rest));rf=sorted(full-set(raw+low+top+bank2));hi=(intercept>>chunk)&((1<<rest)-1)
    append_pair('load second intercept limb',rom(hi,a,bank2,rf),rom(hi,a,bank2,rf,True))
    ff,uu=add_pair(bank2,y[chunk:],None,raw+low+top+bank2,cap,1000);append_pair('upper intercept add',ff,uu)
    append_pair('erase second intercept limb',rom(hi,a,bank2,rf,True),rom(hi,a,bank2,rf))
    inv=[s for part in rev[::-1]for s in part];return f,inv,dict(v=v,r=r,address=a,C=y,h=list(range(11)),k=list(range(22,26)),ledger=ledger,cap=cap)

def check(f,inv,l):
    z=np.load(CAMPAIGN/'root11_64_chart.npz');r=np.arange(2048,dtype=np.uint64);rng=np.random.default_rng(49261)
    h=rng.integers(0,2048,len(r),dtype=np.uint64);k=rng.integers(0,16,len(r),dtype=np.uint64);inp=h|(r<<11)|(k<<22)
    ws=[km.q(i)for i in range(l['cap'])];p=km.Simulator(len(r),seed=290731)
    want=lambda word:((word[None,:]>>np.arange(l['cap'],dtype=np.uint64)[:,None])&1).astype(bool)
    initial=want(inp);p.write_across_shots(ws,initial)
    a=km.Circuit('\n'.join(f));b=km.Circuit('\n'.join(inv));p.do(a)
    mid=want(h|((r>>5)<<16)|(k<<22))
    for i,w in enumerate(l['C']):mid[w]=(z['coefficients']>>i&1).astype(bool)
    observed=p.read_across_shots(ws);j=np.flatnonzero((observed!=mid).any(axis=0))
    if len(j):raise AssertionError(('wrong loaded state',len(j),j[:10],np.flatnonzero(np.any(observed!=mid,axis=1))))
    p.do(b);assert np.array_equal(p.read_across_shots(ws),initial)
    assert p.read_phase_flipped_across_shots(out=int)==0
    return {'checked_inputs':len(r),'dirty_h_k_preserved':True,'all_component_wires_restored':True,'sampled_HMR_phase_failures':0}
def write_result(f,inv,l,tag):
    out=HERE/tag;out.mkdir(exist_ok=True);pr=check(f,inv,l)
    for name,c in [('forward',f),('inverse',inv)]:
        s='\n'.join(c)+'\n';(out/(name+'.kmx')).write_text(s);prog=km.Circuit(s);prog.to_file(str(out/(name+'.kmb')),format='kmb')
        l[name]=dict(ops=len(prog),width=prog.num_qubits,mean_toffolis=exact_expectation(s)['mean_numeric']['toffoli_like'])
    l.update(pr);(out/'component.json').write_text(json.dumps(l,indent=2)+'\n');print(l['forward'],l['inverse'],flush=True)
if __name__=='__main__':
    cap=int(sys.argv[1]) if len(sys.argv)>1 else 43; chunk=int(sys.argv[2]) if len(sys.argv)>2 else 4
    f,inv,lay=compile_c(cap,chunk);write_result(f,inv,lay,f'q{cap}_c{chunk}')
