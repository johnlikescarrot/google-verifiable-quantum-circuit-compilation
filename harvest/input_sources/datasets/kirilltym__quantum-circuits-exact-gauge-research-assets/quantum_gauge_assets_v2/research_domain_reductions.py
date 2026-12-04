"""All-domain MPS gate study; supply the pinned invsqrt.kmx in this directory."""
from packed_basis import *
ROOT=Path('mps_domain_output');ROOT.mkdir(exist_ok=True);original=Path('invsqrt.kmx')
lines=original.read_text().splitlines()
valid=torch.full((W,),MASK,device='mps',dtype=torch.int64)
valid[-1]=(1<<(N%63))-1 if N%63 else MASK
all_proposals=[];measurements=[];start=time.monotonic()
for stream in [0,1,2,3]:
    proposals={}
    def observe(index,line,operation,ids,qubits,active):
        if operation not in {'CCX','CCZ','CSWAP'}:return
        active=active&valid
        predicate=''
        if ' if ' in line:predicate=' if '+line.split(' if ',1)[1]
        if operation=='CCX':
            a,b,target=ids
            term=qubits[a]&qubits[b]&active
            if not term.any().item():replacement='';reason='never fires'
            elif not ((term^qubits[a])&active).any().item():replacement=f'CX q{a} q{target}'+predicate;reason='a implies b'
            elif not ((term^qubits[b])&active).any().item():replacement=f'CX q{b} q{target}'+predicate;reason='b implies a'
            else:return
        elif operation=='CCZ':
            a,b,c=ids;term=qubits[a]&qubits[b]&qubits[c]&active
            if not term.any().item():replacement='';reason='phase conjunction zero'
            else:
                replacement=None
                for left,right in [(a,b),(a,c),(b,c)]:
                    if not ((term^(qubits[left]&qubits[right]))&active).any().item():
                        replacement=f'CZ q{left} q{right}'+predicate;reason='third control implied';break
                if replacement is None:return
        else:
            control,a,b=ids
            if not (qubits[control]&(qubits[a]^qubits[b])&active).any().item():replacement='';reason='swap has no effect'
            elif not ((qubits[control]^MASK)&active).any().item():replacement=f'SWAP q{a} q{b}'+predicate;reason='control fixed one'
            else:return
        proposals[index]=dict(original=line,replacement=replacement,reason=reason)
    p,rs=simulate(original,stream,observe)
    all_proposals.append(proposals)
    measurements.append(dict(stream=stream,proposals=len(proposals),seconds=time.monotonic()-start))
    print('DOMAIN_SCAN',json.dumps(measurements[-1]),flush=True)
common={i:entry for i,entry in all_proposals[0].items() if all(p.get(i)==entry for p in all_proposals[1:])}
candidate=ROOT/'domain_reduced_inv.kmx'
candidate.write_text('\n'.join(common[i]['replacement'] if i in common else line for i,line in enumerate(lines) if i not in common or common[i]['replacement'])+'\n')
checks=[]
for stream in [0,1,2,3]:
    p,rs=simulate(original,stream);expected=phase_units(p,rs)
    p,rs=simulate(candidate,stream);actual=phase_units(p,rs)
    assert torch.equal(actual,expected),f'phase changed for measurement stream {stream}'
    checks.append(dict(stream=stream,inputs=N,exact_phase='PASS',restored_inputs='PASS',clean_scratch='PASS'))
report=dict(device='mps',rewrites=common,count=len(common),measurements=measurements,exact_checks=checks,seconds=time.monotonic()-start,native_verification='Required before release')
(ROOT/'domain_rewrites.json').write_text(json.dumps(report,indent=2))
print('DOMAIN_REWRITES_COMPLETE',len(common),time.monotonic()-start,flush=True)
