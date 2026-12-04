#!/usr/bin/env python3
# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Own full-oracle integration for the mixed irreducible/0/infinity key.

Requires the original verified package and the new research component sources.
No official panels or submission are performed. Default output is UNVERIFIED
until the separately supplied short value/phase runner has checked its bytes.
"""
from pathlib import Path
import argparse
import hashlib
import importlib
import json
import sys
import time
from rebuild_baseline import initialize,NOTICE,ROOT

def configure(key_module='hybrid_key'):
    P=initialize()
    for folder in ('lead','space','arithmetic','algorithm'):
        sys.path.insert(0,str(ROOT/'research'/folder))
    assert key_module in ('hybrid_key','hybrid_key_fused','hybrid_key_fused_aligned','hybrid_key_fused_aligned18')
    Key=importlib.import_module(key_module)
    import no_loan_axis_middle as Middle
    Middle.configure_overrides(P)
    # The adaptive scan reads this provider dynamically. Its public U must
    # be the very same degree68 modulus used by the mixed syndrome transform.
    P.NewScan.geometry=Key.geometry
    assert P.Adaptive.OriginalScan is P.NewScan
    return P,Key

def emit(builder,syndromes,masks,P,Key,stage=lambda _:None):
    assert len(syndromes)==70 and len(masks)==4095
    assert builder.num_allocated_qubits==840
    gauge=P.Adaptive.open_gauge(builder,list(syndromes),masks,stage=stage)
    assert gauge.kind=='gauge' and gauge.compensated and gauge.scans==0
    stage('hybrid_adaptive_mask_gauge')
    key=Key.emit_prefix(builder,syndromes,stage=stage)
    N,D=key['N'],key['D']
    assert len(N)==35 and len(D)==36
    axis=key['axis']
    flag=axis[0] if hasattr(axis,'__len__') else axis
    outer=P.NewOuter.emit_prefix(builder,D,N,gauge_flag=flag,
       gauge_other=key['parked_carry'],fused=False,stage=stage)
    finish=P.P.Finish.emit_prefix(builder,D,N)
    stage('hybrid_finish_prefix')
    scan=P.Adaptive.emit_scan(builder,D,N,masks,gauge,positions=4095,stage=stage)
    assert scan['point_tests']==4026 and scan['full_cycle'] and gauge.scans==1
    reciprocal=P.P.Finish.emit_closing_keep_inverse(builder,D,N,finish)
    stage('hybrid_shared_finish_return')
    P.P.Seam.outer_closing_with_inverse(outer.lender,D,N,outer,reciprocal,stage=stage)
    carrier=outer.core.gauge_carrier
    carrier.clean_boundary()
    assert outer.core.gauge_h_requeries==1 and not outer.core.local_flags
    assert len(outer.core.local_created)==len(outer.core.local_retired)==32
    assert (carrier.parks,carrier.unparks)==(14,14)
    assert carrier.parked_phase_payments==2
    Key.emit_closing(builder,key,stage=stage)
    closure=P.Adaptive.close_gauge(builder,masks,gauge,stage=stage)
    assert gauge.closed and closure['all_owned_classical_bits_retired_zero']
    assert builder.num_allocated_qubits==840
    stage('hybrid_all_original_inputs_restored')
    return dict(candidate=Key.__name__,
       modulus_degree=len(Key.geometry()['U'])-1,physical_scan_positions=4095,
       adaptive_point_tests=scan['point_tests'],cutoff=17,
       original_package_sha256='b4bf4ac45dfabe6473eb14f03e8fe323ae65b834296a2c03b13cfd9c75c9f0ab',
       status='BUILT_OR_COUNTED_ONLY_REQUIRES_SEPARATE_FAST_VERIFICATION')

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--out',type=Path,default=ROOT/'research/candidates/hybrid_endpoints_raw.kmb')
    parser.add_argument('--census',action='store_true')
    parser.add_argument('--ceiling',type=int,default=890)
    parser.add_argument('--key-module',default='hybrid_key',choices=('hybrid_key','hybrid_key_fused','hybrid_key_fused_aligned','hybrid_key_fused_aligned18'))
    args=parser.parse_args();began=time.monotonic();P,Key=configure(args.key_module)
    import kickmix as km
    if args.census:
        from endpoint_allocation_counter import CountingBuilder
        builder=CountingBuilder(args.ceiling)
    else:
        builder=km.CircuitBuilder();builder.set_max_qubits(args.ceiling)
    S=[builder.create_quantum_register(12,'S'+str(i)) for i in range(70)]
    E=[builder.create_classical_register(12,'E'+str(i)) for i in range(4095)]
    stages=[]
    def stage(label):
        if args.census:builder.stage(label)
        row=dict(stage=label,live_Q=builder.num_allocated_qubits,seconds=time.monotonic()-began)
        stages.append(row)
        if len(stages)<5 or (isinstance(label,str) and ('hybrid_' in label or 'endpoint' in label)):
            print(json.dumps(row),flush=True)
    contract=emit(builder,S,E,P,Key,stage)
    args.out.parent.mkdir(parents=True,exist_ok=True)
    if args.census:
        receipt=builder.report()
        receipt.update(notice=NOTICE,contract=contract,seconds=time.monotonic()-began)
        destination=args.out.with_suffix('.census.json')
    else:
        circuit=builder.finish_circuit();circuit.to_file(args.out,format='kmb')
        with args.out.open('rb') as f:digest=hashlib.file_digest(f,'sha256').hexdigest()
        receipt=dict(notice=NOTICE,status='MEASURED_BUILD_ONLY_UNVERIFIED',
          contract=contract,Q=circuit.num_qubits,static_T=circuit.operation_statistics().num_toffoli_like,
          instructions=len(circuit),bits=circuit.num_bits,sha256=digest,
          bytes=args.out.stat().st_size,seconds=time.monotonic()-began,stages=stages)
        destination=args.out.with_suffix('.build.json')
    destination.write_text(json.dumps(receipt,indent=2)+'\n')
    print(json.dumps({k:v for k,v in receipt.items() if k not in ('stages','peak_events','gate_counts')},indent=2),flush=True)

if __name__=='__main__':main()
