# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Actual native resource price of a split low2/counter4 coefficient kernel.

This is a component ledger, not a complete candidate or a phase qualification.
The coefficient integer value is separately checked for all4096 root states.
"""
from pathlib import Path
from types import SimpleNamespace
import argparse
import json
import sys
import numpy as np
import precision_sensitivity as ps


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,required=True);ap.add_argument('--nearest',action='store_true');a=ap.parse_args()
    count_bits=3 if a.nearest else 4;counter_modulus=1<<count_bits;counter_sign=counter_modulus//2
    variant,_,oracle=ps.ra.load_everything();modules=variant.install();base=modules['lifecycle'].baseline;ar=base.ar;km=base.km
    sys.path.insert(0,str(Path(__file__).parent/'runtime/tools'))
    from branch_prover import generated_text
    from fourier_resource_expectation import exact_expectation
    v=np.arange(4096,dtype=np.int64);model=oracle._model.MODEL
    A=np.asarray(model['A'],np.int64)[v>>5];S=np.asarray(model['S'],np.int64)[v>>5]
    lc=A&3;hi=(A>>2)&31;counter_min=0;counter_max=0
    for i in range(5):
        shift=4-i;sig=(v>>i)&1;source=S>>(shift+1)
        c=(((S>>shift)&1)*(1-sig)+((S>>(shift-1))&1)*sig) if shift else (1-sig)*(S&1)
        rounded=(source>>1)&1 if a.nearest else 0
        lc=(lc+(1-2*sig)*((source&3)+c-4*rounded))&((counter_modulus<<2)-1);hi=(hi+(1-2*sig)*((source>>2)+rounded))&31
        signed=((lc>>2)+counter_sign)%counter_modulus-counter_sign;counter_min=min(counter_min,int(signed.min()));counter_max=max(counter_max,int(signed.max()))
    hi=(hi+signed)&31;low=(lc&3)|(hi<<2);sig=(v>>4)&1
    wrap=(((A>>6)&1)^sig)*(((low>>6)&1)^sig^1)
    D=((((A>>7)+(1-2*sig)*wrap)&63)<<7)|low
    assert np.array_equal(D,np.asarray(model['D'],np.int64))

    def build(inverse):
        b=km.CircuitBuilder();b.set_max_qubits(46+count_bits)
        wires=list(b.alloc_qubits(43));D=wires[:13];slope=wires[13:19];r=wires[19:24];dummy=wires[24:]
        snap=b.alloc_qubits(1)[0];b.cx(D[6],snap);counter=list(b.alloc_qubits(count_bits));lowword=D[:2]+counter
        rows=[]
        def disposable(source,target,carry,erase,signed_source=False):
            aa,bb,preserve=ar._inputs(source,target,carry,signed_source)
            incoming=carry;debts={}
            for pos,(x,y) in enumerate(zip(aa[:-2],bb[:-2])):
                frame=ar._compute_carry(b,x,y,incoming,preserve=preserve);ar._sum_keep_carry(b,frame)
                if pos==0:erase(incoming)
                else:
                    m=b.alloc_bits(1)[0];b.hmr(incoming,m);b.free(incoming);debts[pos]=m
                incoming=frame.outgoing
            ar._finish_top(b,aa,bb,incoming,preserve)
            m=b.alloc_bits(1)[0];b.hmr(incoming,m);b.free(incoming);debts[len(bb)-2]=m
            return ar.CarryDebt(debts,len(bb))
        for i in range(5):
            shift=4-i;source=slope[shift+1:];q=r[i]
            for w in lowword:b.cx(q,w)
            carry=base._coefficient_carry(b,slope,q,shift)
            dl=disposable(source[:2],lowword,carry,
                lambda value,q=q,shift=shift:base._clear_coefficient_carry(b,slope,q,shift,value),signed_source=a.nearest and len(source)>=2)
            for w in lowword:b.cx(q,w)
            for w in D[2:7]:b.cx(q,w)
            dh=ar.forward_add(b,source[2:],D[2:7],carry_in=source[1] if a.nearest and len(source)>=2 else False)
            for w in D[2:7]:b.cx(q,w)
            rows.append((dl,dh))
        dc=ar.forward_add(b,counter,D[2:7],signed_source=True)
        token=ar.DeferredBoundedToken(SimpleNamespace(last=5,signed_source=False),snap,7,[])
        # The existing original bounded-overflow operation is unchanged.
        sig=r[4];top=D[6];b.cx(sig,snap);b.cx(sig,top);b.x(top)
        wrapq=b.alloc_qubits(1)[0];b.ccx(snap,top,wrapq)
        for q in D[7:]:b.cx(sig,q)
        def erase(q):b.del_and(snap,top,q);b.free(q)
        token.overflow_debt=disposable([],D[7:],wrapq,erase)
        for q in D[7:]:b.cx(sig,q)
        b.x(top);b.cx(sig,top);b.cx(sig,snap)
        forward_owners=b.num_allocated_qubits
        if inverse:
            # Four fewer ordinary data owners at the actual inverse entry.
            for q in dummy[-4:]:b.free(q)
            dirty=r+dummy[:-4]
            ar._deferred_overflow(b,r,slope,D,token,inverse=True)
            saved=ar.release_saved_bit(b,snap)
            ar.inverse_add(b,counter,D[2:7],dc,signed_source=True,dirty_wires=dirty+D[:2]+D[7:])
            for i in reversed(range(5)):
                shift=4-i;source=slope[shift+1:];q=r[i];dl,dh=rows[i]
                for w in D[2:7]:b.cx(q,w)
                ar.inverse_add(b,source[2:],D[2:7],dh,carry_in=source[1] if a.nearest and len(source)>=2 else False,dirty_wires=dirty+D[:2]+D[7:]+counter)
                for w in D[2:7]:b.cx(q,w)
                for w in lowword:b.cx(q,w)
                carry=base._coefficient_carry(b,slope,q,shift)
                def erase(value,q=q,shift=shift):base._clear_coefficient_carry(b,slope,q,shift,value)
                def regenerate(q=q,shift=shift):return base._coefficient_carry(b,slope,q,shift)
                released=ar.inverse_add(b,source[:2],lowword,dl,carry_in=carry,
                    signed_source=a.nearest and len(source)>=2,dirty_wires=dirty+D[2:],
                    carry_lifecycle=None if a.nearest and len(source)>=2 else (erase,regenerate))
                if not released:base._clear_coefficient_carry(b,slope,q,shift,carry)
                for w in lowword:b.cx(q,w)
            ar.repay_saved_bit(b,D[6],saved)
            for q in counter:b.free(q)
            assert all(dl.consumed and dh.consumed for dl,dh in rows)
        circuit=b.finish_circuit();text=generated_text(circuit)
        return circuit,text,exact_expectation(text),forward_owners

    a.out.mkdir(parents=True,exist_ok=True)
    f,ft,fc,owners=build(False);p,pt,pc,_=build(True)
    f.to_file(str(a.out/'forward_open.kmb'),format='kmb');p.to_file(str(a.out/'roundtrip.kmb'),format='kmb')
    (a.out/'forward_open.kmx').write_text(ft);(a.out/'roundtrip.kmx').write_text(pt)
    fmean=fc['mean_numeric']['toffoli_like'];imean=pc['mean_numeric']['toffoli_like']-fmean
    report=dict(status='NATIVE_COMPONENT_RESOURCE_LEDGER_NOT_FULL_CANDIDATE',integer_roots_checked=4096,
        exact_integer_coefficient_match=True,counter_signed_range=[counter_min,counter_max],counter_bits=count_bits,
        rounding_mode='nearest' if a.nearest else 'floor',
        Q=p.num_qubits,forward_live_owners=owners,forward_expected_Toffolis=fmean,
        inverse_expected_Toffolis=imean,two_forward_plus_inverse=2*fmean+imean,
        baseline_component_two_forward_plus_inverse=118,
        gross_component_saving=118-(2*fmean+imean),
        forward_expectation=fc,roundtrip_expectation=pc,
        missing_validation='Native full input/all-HMR component proof and whole-circuit integration not run.',
        official_salt_panels_run=0)
    (a.out/'ledger.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2),flush=True)


if __name__=='__main__':main()
