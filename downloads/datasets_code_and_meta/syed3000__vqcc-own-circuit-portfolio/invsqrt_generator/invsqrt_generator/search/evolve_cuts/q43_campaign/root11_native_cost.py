"""Compile reversible root and divider components from the in-project release."""
import json
import os
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
PROJECT=HERE.parents[1]
private_parent=str(PROJECT.parent) + '/'
allowed=str(PROJECT) + '/'


def keep_local(event,args):
    if event=='open' and isinstance(args[0],(str,bytes,os.PathLike)):
        path=os.path.abspath(os.fsdecode(args[0]))
        if path.startswith(private_parent) and not path.startswith(allowed):
            raise PermissionError('a dependency requested a file outside this project')


def run():
    sys.addaudithook(keep_local)
    src=PROJECT/'fusion3_reduced_anchor/reference_build/incumbent_sources/frozen_source/fusion'
    sys.path.insert(0,str(src))
    import root11_unit
    import root11_divider
    from precision_sensitivity import ra
    ra.load_everything()
    from branch_prover import generated_text
    from fourier_resource_expectation import exact_expectation
    kind=sys.argv[1]
    if kind=='root':
        _,f,p,_,_,_=root11_unit.build()
        ft,rt=generated_text(f),generated_text(p)
        report=dict(kind=kind,width=p.num_qubits,
                    forward=exact_expectation(ft)['mean_numeric']['toffoli_like'],
                    combined=exact_expectation(rt)['mean_numeric']['toffoli_like'])
        title='root11_native_root'
    else:
        width,cap,delta=map(int,sys.argv[2:5])
        f,p,_,_,detail=root11_divider.native_build(width=width,extra_k=1,cap=cap,late_k_delta=delta,last_row=36)
        report={k:v for k,v in detail.items() if k!='full_expectation'}
        title=f'root11_native_div_w{width}_q{cap}_d{delta}'
    out=HERE/title
    out.mkdir(exist_ok=True)
    f.to_file(str(out/'forward.kmb'),format='kmb')
    p.to_file(str(out/'roundtrip.kmb'),format='kmb')
    (out/'component.json').write_text(json.dumps(report,indent=2)+'\n')
    print(report,flush=True)


if __name__=='__main__':
    run()
