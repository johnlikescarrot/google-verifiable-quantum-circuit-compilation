# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Bounded native product ledger for root11/C14 with a half numerator.

Only the product component is emitted. Seed generation/erasure, correction
lookup, owner retirement, table loading, accuracy and whole-circuit proofs
are explicitly outside this ledger.
"""
from pathlib import Path
import argparse
import hashlib
import json
import root11_product as product

NOTICE='Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.'


def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--out',type=Path,required=True)
    a=ap.parse_args();a.out.mkdir(parents=True,exist_ok=True);rows=[]
    for cap in (46,45):
        for inverse_owners in (43,42,41,40):
            directory=a.out/f'q{cap}_inverse{inverse_owners}';directory.mkdir(exist_ok=True)
            f,p,ft,pt,fc,pc=product.native_build(cap=cap,owners=43,odd=True,extra_coefficient_bits=1,
                inverse_owners=inverse_owners,residual_bits=11,seed_bits=4,product_shift=1)
            f.to_file(str(directory/'forward.kmb'),format='kmb');p.to_file(str(directory/'roundtrip.kmb'),format='kmb')
            (directory/'forward.kmx').write_text(ft);(directory/'roundtrip.kmx').write_text(pt)
            forward=fc['mean_numeric']['toffoli_like'];total=pc['mean_numeric']['toffoli_like']
            row=dict(cap=cap,emitted_Q=p.num_qubits,forward_owners=43,inverse_owners=inverse_owners,
                forward_Toffolis=forward,inverse_Toffolis=total-forward,total_Toffolis=total,
                roundtrip_sha256=hashlib.sha256((directory/'roundtrip.kmb').read_bytes()).hexdigest())
            if cap==46:
                _,_,_,_,old_fc,old_pc=product.native_build(cap=46,owners=44,odd=True,extra_coefficient_bits=1,
                    inverse_owners=inverse_owners+1,residual_bits=11)
                old_total=old_pc['mean_numeric']['toffoli_like']
                row.update(old_forward_owners=44,old_inverse_owners=inverse_owners+1,
                    old_forward_Toffolis=old_fc['mean_numeric']['toffoli_like'],old_total_Toffolis=old_total,
                    product_only_saving=old_total-total)
            rows.append(row);print(json.dumps(row),flush=True)
    report=dict(notice=NOTICE,status='NATIVE_ROOT11_C14_HALF_PRODUCT_COMPONENT_LEDGER_ONLY',
        seed_bits=4,residual_bits=11,coefficient_bits=14,first_shift=10,parity_bit=10,rows=rows,
        source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        product_source_sha256=hashlib.sha256(Path(product.__file__).read_bytes()).hexdigest(),
        seed_generation_or_discarded_seed_bit_cleanup_not_included=True,
        correction_lookup_or_owner_retirement_not_included=True,
        full_domain_physical_or_accuracy_proof_claimed=False,all_HMR_component_proof_claimed=False,
        whole_circuit_candidate=False,official_salt_panels_run=0)
    (a.out/'ledger.json').write_text(json.dumps(report,indent=2)+'\n')


if __name__=='__main__':main()
