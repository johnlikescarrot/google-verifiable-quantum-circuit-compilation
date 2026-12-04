# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0.
# Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Record exact component expectations during a byte-identical bank rebuild."""
from pathlib import Path
from types import SimpleNamespace
import argparse
import importlib.util
import json
import sys

HERE=Path(__file__).resolve().parent


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,required=True);a=ap.parse_args()
    bank=HERE/'banked_q46_selective27';sys.path.insert(0,str(bank));sys.path.insert(0,str(bank/'runtime/tools'))
    import build_variant as bv
    original_build=bv.build;records=[]
    def instrument(ctx):
        from branch_prover import generated_text
        from fourier_resource_expectation import exact_expectation
        def capture(b):return exact_expectation(generated_text(b.finish_circuit()))['mean_numeric']
        def wrap(module,name,label):
            old=getattr(module,name)
            def measured(b,*args,**kwargs):
                before=capture(b);entry=b.num_allocated_qubits
                result=old(b,*args,**kwargs);after=capture(b)
                records.append(dict(label=label,entry_owners=entry,exit_owners=b.num_allocated_qubits,
                    exact_expectation={key:after[key]-before[key] for key in before}))
                return result
            setattr(module,name,measured)
        for name in ('compute_divider','phase_endpoint','cleanup_divider'):
            wrap(ctx.old.divider,name,name)
        for name in ('product_forward','seed_forward','seed_cleanup'):
            wrap(ctx.baseline,name,name)
        wrap(ctx.components['lifecycle'],'product_inverse','product_inverse')
    def build(patch=None,Q=None):
        assert patch is not None;patch.modules.append(SimpleNamespace(apply=instrument))
        return original_build(patch,Q)
    bv.build=build
    spec=importlib.util.spec_from_file_location('_fusion_frozen_width_probe',bank/'width_probe.py')
    module=importlib.util.module_from_spec(spec);sys.modules[spec.name]=module;spec.loader.exec_module(module)
    sys.argv=[str(bank/'width_probe.py'),'--base','46','--strict','--windows','',
              '--precision-k','1','--precision-start','27','--native-tail',
              '--angles',str(bank/'root_refit_k1_from27.json'),'--out',str(a.out)]
    # The frozen angle file location is read from its manifest if nested.
    if not Path(sys.argv[-3]).exists():
        candidates=list(bank.rglob('root_refit_k1_from27.json'));assert len(candidates)==1
        sys.argv[-3]=str(candidates[0])
    module.main()
    study=json.loads((a.out/'study.json').read_text());assert study['emitted']
    assert study['kmb_sha256']=='de5136f144e9cc70c271bc2e169636f076636b213f2b99c90c87a3222f22d6d6'
    report=dict(status='EXACT_BANK_NATIVE_COMPONENT_EXPECTATIONS_BYTE_IDENTICAL_REBUILD',
        raw_kmb_sha256=study['kmb_sha256'],Q=study['Q'],components=records,
        final_finishing_passes_not_in_component_totals=True,official_salt_panels_run=0)
    (a.out/'components.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2),flush=True)


if __name__=='__main__':main()
