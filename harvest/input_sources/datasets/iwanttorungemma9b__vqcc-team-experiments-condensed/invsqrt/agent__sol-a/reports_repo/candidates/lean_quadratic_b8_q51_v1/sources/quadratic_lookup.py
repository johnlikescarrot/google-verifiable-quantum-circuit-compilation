"""Clean-output lookup by AND-encoded features and Clifford HMR recoding."""
import kickmix as km
from pathlib import Path
import json
from staged_intercept import quadratic_xor,quadratic_measurement_repair,linear_frame,undo_frame
P=Path(__file__).resolve().parent


def load(b,address,program,after_encoding=None,return_handle=False):
    refs={j:q for j,q in enumerate(address)}
    for j,(a,c) in enumerate(program['initial_code']):
        target=b.alloc_qubits(1)[0];inputs=[refs[k] for k in range(8+j)]
        aa,cc=a>>1,c>>1
        if aa==cc:
            if (a&1)==(c&1):
                if a&1:b.x(target)
                for k,q in enumerate(inputs):
                    if aa>>k&1:b.cx(q,target)
        elif not aa or not cc:
            constant,variable=(a,c) if not aa else (c,a)
            if constant&1:
                if variable&1:b.x(target)
                for k,q in enumerate(inputs):
                    if variable>>(k+1)&1:b.cx(q,target)
        else:
            left,right,operations=linear_frame(b,inputs,aa,cc)
            if a&1:b.x(left)
            if c&1:b.x(right)
            b.init_and(left,right,target)
            if c&1:b.x(right)
            if a&1:b.x(left)
            undo_frame(b,operations)
        refs[8+j]=target
    if after_encoding is not None:after_encoding(refs)
    def erase(record):
        m=b.alloc_bits(1)[0];b.hmr(refs[record['erase_id']],m);b.free(refs[record['erase_id']])
        inputs=[refs[i] for i in record['repair_inputs']]
        quadratic_measurement_repair(b,inputs,record['repair'],m);b.free(m)
        del refs[record['erase_id']]
    for record in program['steps']:
        target=b.alloc_qubits(1)[0]
        quadratic_xor(b,[refs[i] for i in record['inputs']],record['formula'],target)
        refs[record['output_id']]=target
        if 'erase_id' in record:erase(record)
    for record in program['tail']:erase(record)
    word=km.array([refs[i] for i in program['outputs']])
    if return_handle:return dict(word=word,refs=refs,address=list(address),program=program)
    return word


def restore_consumed(b,handle):
    """Release high coefficient bits, restoring physical address slots."""
    refs=handle['refs'];program=handle['program']
    for record in program['restore']:
        erased=record['erase_id'];m=b.alloc_bits(1)[0]
        b.hmr(refs[erased],m);b.free(refs[erased]);del refs[erased]
        quadratic_measurement_repair(b,[refs[i] for i in record['inputs']],record['repair'],m);b.free(m)
        bit=record['restore_address_bit'];physical=handle['address'][bit]
        if physical.id in b.live:
            owner=next(i for i,q in refs.items() if q.id==physical.id)
            moved=b.alloc_qubits(1)[0];b.swap(physical,moved);b.free(physical);refs[owner]=moved
        target=b.alloc_specific_qubit(physical)
        quadratic_xor(b,[refs[i] for i in record['inputs']],record['formula'],target)
        refs[bit]=target
    retained=len(program['outputs'])-len(program['consumed_address'])
    return km.array([refs[i] for i in program['outputs'][:retained]])


def load_consuming_intercept(b,address,residual,coarse):
    """A 20-bit intercept with three consumed address slots and 17-bit R."""
    assert len(residual)==12 and len(coarse)==7
    program=json.loads((P/'quadratic_lookup_intercept_low20_c3.json').read_text())
    b.free(residual[0])
    def after_encoding(refs):
        b.cx(coarse[0],residual[11]);m=b.alloc_bits(1)[0]
        b.hmr(residual[11],m);b.free(residual[11])
        quadratic_measurement_repair(b,[refs[i] for i in range(25)],program['residual_release_phase'],m)
        b.free(m)
    handle=load(b,address,program,after_encoding=after_encoding,return_handle=True)
    handle.update(residual_middle=list(residual[1:11]),coarse=list(coarse))
    return handle


def release_consuming_intercept(b,handle):
    loaded=restore_consumed(b,handle)
    from staged_intercept import recover_residual
    bridge=json.loads((P/'residual_release_quadratic.json').read_text())
    recovery=dict(loaded15=list(loaded[:15]),address=handle['address'],bridge=bridge,
                  residual_middle=handle['residual_middle'],coarse=handle['coarse'])
    residual=recover_residual(b,recovery)
    return loaded,residual
