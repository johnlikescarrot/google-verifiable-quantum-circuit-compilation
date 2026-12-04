"""Maintain a reproducible component population and a parity-explicit paired release."""
from build import *
from hashlib import sha256
import root11_unit
from branch_prover import Program
from common import with_registers
MUT={
'q43_c4':('fixed F16+ 12-bit root','Split both intercept loads at four low bits'),
'q43_c0':('q43_c4','Load the systematic nine-bit low intercept and recover its binary overflow'),
'q44_c0':('q43_c0','Exchange one extra workspace qubit for cheaper adder repayment'),
'q42_c-1':('q43_c0','Direct reversible slope/intercept truth charts with residual overwrite'),
'q43_c-1':('q42_c-1','Give the Q42 chart transition one more arithmetic carry wire'),
'q44_c-1':('q43_c-1','Give the Q43 chart transition one more arithmetic carry wire'),
'q42_c-2':('q42_c-1','Compile joint slope and row exception with two three-bit monomial banks'),
'q42_c-3':('q42_c-2','Repair the overflow witness on reachable coefficient/address pairs'),
'q42_c-4':('q42_c-3','Fuse table-only helper retirements and rank-optimize the reversible transport'),
}
def log_pop():
    rows=[];best={}
    for name,(parent,mutation) in MUT.items():
        source=HERE/name/'component.json'
        if not source.exists():continue
        a=json.loads(source.read_text());w=a['cap'];f=a['forward']['mean_toffolis'];u=a['inverse']['mean_toffolis'];obj=f+u
        elite=(obj<best.get(w,float('inf')));best[w]=min(obj,best.get(w,float('inf')))
        rows.append(dict(candidate=name,parent=parent,mutation=mutation,peak=w,forward=f,inverse=u,objective=obj,objective_name='sum of expected coefficient forward and arithmetic inverse Toffolis',validation='All 2,048 coefficients and restored qubits; sampled measurement phase per input',elite_within_width_when_scored=elite,hash_forward=sha256((source.parent/'forward.kmb').read_bytes()).hexdigest(),hash_inverse=sha256((source.parent/'inverse.kmb').read_bytes()).hexdigest(),full_fusion=False))
    (HERE/'population.jsonl').write_text(''.join(json.dumps(r,sort_keys=True)+'\n'for r in rows))
def parity(name):
    src=HERE/name;doc=json.loads((src/'component.json').read_text());assert doc['cap']==42
    rail=42;copy=[f'CX q11 q{rail}',f'CX q12 q{rail}'];f=copy+(src/'forward.kmx').read_text().splitlines();u=(src/'inverse.kmx').read_text().splitlines()+copy[::-1]
    regs=with_registers(km.Circuit('\n'.join(f)),{'x':[km.q(i)for i in range(22)]})
    ft=generated_text(regs)
    dst=HERE/(name+'_parity');dst.mkdir(exist_ok=True)
    for w,text in [('forward',ft),('inverse','\n'.join(u)+'\n')]:
        (dst/(w+'.kmx')).write_text(text);km.Circuit(text).to_file(str(dst/(w+'.kmb')),format='kmb')
    coeff=np.load(CAMPAIGN/'root11_64_chart.npz')['coefficients'].astype(np.uint64);v=np.arange(2048,dtype=np.uint64);px=(v^(v>>1))&1
    # Encode C and its still-live parity witness together so every wrong intermediate tuple changes the fingerprint phase.
    weights=doc['C']+[rail];fp=''.join(f'Z_POW q{w} {2.**(j-14):.15f}\n'for j,w in enumerate(weights))
    ct=ft+fp+'\n'.join(u)+'\n';prog=Program(ct);assert prog.modulus==1<<15
    root=variant.install()['root'];proof,path=root11_unit.checker(root);proof.CANDIDATE_MODULUS=1<<15
    h=(v*1627+1453)&2047;xs=h|(v<<11);want=coeff|(px<<14);r=proof.prove_native_chunk(prog,xs,want)
    doc.update(compiled_width=km.Circuit(ct).num_qubits,parity_wire=rail,explicit='p=(v0 XOR v1), copied before consuming the original residue; cleared after restoration',all_measurement_transcripts=r,fingerprint_checker_sha256=sha256(path.read_bytes()).hexdigest(),all_2048_root_codes=True,primary_source=name)
    (dst/'component.json').write_text(json.dumps(doc,indent=2)+'\n');print(dst.name,r,flush=True)
if __name__=='__main__':log_pop();parity(sys.argv[1])
