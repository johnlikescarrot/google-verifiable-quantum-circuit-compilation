"""Transfer a verified growing coefficient accumulator onto a folded Q42 parent."""
import hashlib
import json
from pathlib import Path
import re
import sys

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'q43_pair'),str(HERE.parent/'q43_frontend/e2_crossover')]
from expanding import oplines,smoke
from q42_port import abstract,qmap,rename,km


def find(lines,pattern,abstract_wires=False):
    if abstract_wires:
        pattern=[abstract(s) for s in pattern]
        lines=[abstract(s) for s in lines]
    matches=[i for i,first in enumerate(lines) if first==pattern[0] and lines[i:i+len(pattern)]==pattern]
    if len(matches)!=1:raise ValueError(('ambiguous port',len(matches),matches[:9]))
    return matches[0]


def cross(source,out):
    elite=HERE.parent/'q43_frontend/e2_crossover/expanding_first'
    approved=json.loads((elite/'rust.log').read_text().split('Verifier process-group')[0])
    assert approved['status']=='PASS' and approved['verified_shots']==200540928
    assert hashlib.sha256((elite/'invsqrt.kmb').read_bytes()).hexdigest()==approved['circuit_sha256']
    q43=(elite/'invsqrt.kmx').read_text().splitlines()
    q42=source.read_text().splitlines()
    before=oplines[3174:3570]
    changed_start=find(q43,oplines[3158:3174])+16
    changed_end=find(q43,oplines[3570:3595])
    first=find(q42,before,True)
    map43=qmap(before,q42[first:first+len(before)])
    second_pattern=oplines[24812:24950]
    se=find(q42,second_pattern,True)
    paymap=qmap(second_pattern,q42[se:se+len(second_pattern)])
    phase_port=se+(24865-24813)
    remap={}
    for j in range(5):
        assert not any(re.search(fr'\bb{28000+j}\b',s) for s in q42)
    pay=[rename(f'Z q{w} if b{28000+j}',paymap,remap) for j,w in enumerate([18,0,21,29,27])]
    q42[phase_port:phase_port]=pay
    q42[first:first+len(before)]=[rename(s,map43,remap) for s in q43[changed_start:changed_end]]
    out.mkdir(exist_ok=True)
    text='\n'.join(q42)+'\n';(out/'invsqrt.kmx').write_text(text)
    c=km.Circuit(text);c.to_file(str(out/'invsqrt.kmb'),format='kmb')
    assert c.num_qubits==42
    sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
    (out/'build.json').write_text(json.dumps(dict(parents=[sha(source.with_suffix('.kmb')),approved['circuit_sha256']],
                 mutation='Port expanding first coefficient with five HMR sign payments',inlet=first,
                 payment_in_parent=phase_port,sha256=sha(out/'invsqrt.kmb'),width=42),indent=1)+'\n')
    smoke(source,out,4096)
    res=json.loads((out/'smoke.json').read_text())
    assert not res['cleanup_failures'] and not res['phase_failures']


def second_cross(source,out):
    from second import snapshot_payment
    e2=HERE.parent/'q43_frontend/e2_crossover'
    q1=(e2/'expanding_first/invsqrt.kmx').read_text().splitlines()
    q2=(e2/'expanding_both/invsqrt.kmx').read_text().splitlines()
    q42=source.read_text().splitlines()
    orig=oplines[24864:25265]
    start43=find(q1,orig)
    assert q1[:start43]==q2[:start43]
    stop43=find(q2,oplines[25265:25295])
    start42=find(q42,orig,True)
    mp=qmap(orig,q42[start42:start42+len(orig)])
    paid=snapshot_payment()
    reference=oplines[29594-175:29594+175]
    qpos=find(q42,reference,True)
    pmap=qmap(reference,q42[qpos:qpos+len(reference)])
    q42[qpos+175:qpos+175]=[rename(s,pmap,{}) for s in paid]
    q42[start42:start42+len(orig)]=[rename(s,mp,{}) for s in q2[start43:stop43]]
    out.mkdir(exist_ok=True)
    text='\n'.join(q42)+'\n'
    (out/'invsqrt.kmx').write_text(text)
    circ=km.Circuit(text);circ.to_file(str(out/'invsqrt.kmb'),format='kmb')
    assert circ.num_qubits==42
    sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
    (out/'build.json').write_text(json.dumps(dict(parents=[sha(source.with_suffix('.kmb')),sha(e2/'expanding_both/invsqrt.kmb')],
                mutation='Port second growing accumulator with classical carry-phase corrections',
                first_replaced=start42,payment_at=qpos+175,width=42,sha256=sha(out/'invsqrt.kmb')),indent=1)+'\n')
    smoke(source,out,8192)
    check=json.loads((out/'smoke.json').read_text())
    assert not check['phase_failures'] and not check['cleanup_failures']


if __name__=='__main__':
    fn=second_cross if len(sys.argv)>3 and sys.argv[3]=='second' else cross
    fn(HERE.parent/sys.argv[1]/'invsqrt.kmx',HERE/sys.argv[2])
