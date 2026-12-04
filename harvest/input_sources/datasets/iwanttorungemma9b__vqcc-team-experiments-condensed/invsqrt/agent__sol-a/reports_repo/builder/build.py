"""CircuitBuilder reconstruction with exact gate order and editable stage/angle data.

This baseline replay is intentionally labeled partial structural recovery. The
stage templates retain compiled logic until coefficient/arithmetic recovery is
complete. No imported original circuit is used during construction.
"""
from pathlib import Path
import json, hashlib, argparse
import kickmix as km
HERE=Path(__file__).resolve().parent

def build(data=None, angles=None):
    data=data or json.loads((HERE/'replay_data.json').read_text())
    b=km.CircuitBuilder();b.create_quantum_register(22,'x');b.alloc_qubits(40)
    spec=[];rot=0
    for stage in data['stages']:
        for line in stage['instructions']:
            p=line.split();op=p[0];cond=int(p[-1][1:]) if 'if' in p else None
            if op=='PUSH_CONDITION':b.push_condition(km.b(cond));spec.append((False,None));continue
            if op=='POP_CONDITION':b.pop_condition();spec.append((False,None));continue
            if cond is not None:b.push_condition(km.b(cond));p=p[:-2]
            args=[km.q(int(v[1:])) if v.startswith('q') else km.b(int(v[1:])) for v in p[1:] if v[0] in 'qb']
            if op=='R':b.reset(*args)
            elif op=='HMR':b.hmr(*args)
            elif op=='NEG':b.neg()
            elif op=='BIT_STORE0':b.bit_store(args[0],False)
            elif op=='BIT_STORE1':b.bit_store(args[0],True)
            elif op=='BIT_INVERT':b.x(args[0])
            elif op=='Z_POW':
                exponent=angles[rot] if angles is not None else p[2]
                b.z_pow(args[0],exponent);rot+=1
            else:getattr(b,op.lower())(*args)
            if cond is not None:b.pop_condition()
            spec.append((cond is not None,cond))
    # CircuitBuilder exposes condition blocks rather than a generic per-gate
    # predicate. Fold only the synthetic wrappers back to native inline guards.
    raw=str(b.finish_circuit()).splitlines();out=raw[:23];idx=23
    for wrap,cond in spec:
        if wrap:
            assert raw[idx]==f'PUSH_CONDITION if b{cond}'
            assert raw[idx+2]=='POP_CONDITION'
            out.append(raw[idx+1]+f' if b{cond}');idx+=3
        else:out.append(raw[idx]);idx+=1
    assert idx==len(raw),(idx,len(raw))
    return km.Circuit('\n'.join(out))

def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,default=HERE/'regenerated.kmb');p.add_argument('--angles',type=Path);a=p.parse_args()
    c=build(angles=json.loads(a.angles.read_text()) if a.angles else None)
    c.to_file(str(a.output),format='kmb');c.to_file(str(a.output.with_suffix('.kmx')),format='kmx')
    print(json.dumps(dict(qubits=c.num_qubits,instructions=len(c),sha256=hashlib.sha256(a.output.read_bytes()).hexdigest()),indent=2))
if __name__=='__main__':main()
