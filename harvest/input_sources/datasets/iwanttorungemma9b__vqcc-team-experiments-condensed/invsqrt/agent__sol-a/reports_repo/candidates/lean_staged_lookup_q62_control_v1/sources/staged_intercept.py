"""An exact staged coefficient lookup that temporarily releases two addresses.

The 17 initially loaded bits plus five mantissa address bits and parity
span the full 256-leaf truth space quadratically. Remaining coefficients
and missing addresses have frozen, independently checked quadratic forms.
"""
from pathlib import Path
import json
from capped_lookup import lookup

P=Path(__file__).resolve().parent


def _xor_linear(b,inputs,mask,target):
    for j,q in enumerate(inputs):
        if mask>>j&1:b.cx(q,target)


def quadratic_xor(b,inputs,formula,target):
    affine=formula['affine']
    if affine&1:b.x(target)
    _xor_linear(b,inputs,affine>>1,target)
    left,right=list(b.alloc_qubits(2))
    for a,c in formula['factors']:
        _xor_linear(b,inputs,a,left);_xor_linear(b,inputs,c,right)
        b.ccx(left,right,target)
        _xor_linear(b,inputs,c,right);_xor_linear(b,inputs,a,left)
    b.free([left,right])


def quadratic_measurement_repair(b,inputs,formula,outcome):
    # An arbitrary quadratic phase uses only Clifford gates after computing
    # its affine factors. Its measurement-conditioned Toffoli cost is ZERO.
    affine=formula['affine'];b.push_condition(outcome)
    if affine&1:b.neg()
    for j,q in enumerate(inputs):
        if affine>>(j+1)&1:b.z(q)
    b.pop_condition()
    left,right=list(b.alloc_qubits(2))
    for a,c in formula['factors']:
        _xor_linear(b,inputs,a,left);_xor_linear(b,inputs,c,right)
        b.push_condition(outcome);b.cz(left,right);b.pop_condition()
        _xor_linear(b,inputs,c,right);_xor_linear(b,inputs,a,left)
    b.free([left,right])


def load(b,address,table,borrowed=(),data=None):
    """Return the 20-bit coefficient; caller preserves it until release()."""
    data=data or json.loads((P/'staged_intercept_quadratic.json').read_text())
    assert len(address)==8 and len(table)==256
    # Reject tables other than the one whose exact formulas are certified.
    expected=[r['intercept_low'] for r in json.loads((P/'model_data.json').read_text())['rows']]
    assert list(table)==expected
    loaded=b.alloc_qubits(17)
    lookup(b,address,loaded,[v&((1<<17)-1) for v in table],max_helpers=5,borrowed=borrowed)
    return _complete(b,address,loaded,data)


def _complete(b,address,loaded,data):
    address_outcomes={}
    for j in [5,6]:
        m=b.alloc_bits(1)[0];b.hmr(address[j],m);b.free(address[j]);address_outcomes[j]=m
    inputs=list(loaded)+list(address[:5])+[address[7]]
    extra=b.alloc_qubits(3)
    for q,formula in zip(extra,data['formulas'][:3]):quadratic_xor(b,inputs,formula,q)
    return dict(word=list(loaded)+list(extra),loaded=loaded,extra=extra,inputs=inputs,
                address=list(address),address_outcomes=address_outcomes,data=data)


def load_from_residual(b,address,table,residual,coarse,borrowed=()):
    """Use a 15-bit prefix to release the doubled-residual's two extra wires.

    Required interface: len(residual)=12, len(coarse)=7, residual[0]=0,
    residual[11] XOR coarse[0] = original coarse-base bit 0. No original
    derivative assumption is used after this explicit identity is checked.
    """
    assert len(residual)==12 and len(coarse)==7
    data=json.loads((P/'staged_intercept_quadratic.json').read_text())
    bridge=json.loads((P/'residual_release_quadratic.json').read_text())
    expected=[r['intercept_low'] for r in json.loads((P/'model_data.json').read_text())['rows']]
    assert list(table)==expected
    loaded15=b.alloc_qubits(15)
    lookup(b,address,loaded15,[v&32767 for v in table],max_helpers=5,borrowed=borrowed)
    bridge_inputs=list(loaded15)+list(address)
    b.cx(coarse[0],residual[11]);m=b.alloc_bits(1)[0];b.hmr(residual[11],m)
    b.free([residual[0],residual[11]])
    quadratic_measurement_repair(b,bridge_inputs,bridge['formulas'][2],m);b.free(m)
    next2=b.alloc_qubits(2)
    for q,formula in zip(next2,bridge['formulas'][:2]):quadratic_xor(b,bridge_inputs,formula,q)
    handle=_complete(b,address,list(loaded15)+list(next2),data)
    handle.update(bridge=bridge,loaded15=loaded15,residual_middle=list(residual[1:11]),coarse=list(coarse))
    return handle


def recover_residual(b,handle):
    """Call after release(); retain the 17 loaded coefficient bits meanwhile."""
    inputs=list(handle['loaded15'])+handle['address']
    carry=b.alloc_qubits(1)[0]
    quadratic_xor(b,inputs,handle['bridge']['formulas'][2],carry)
    b.cx(handle['coarse'][0],carry)
    zero=b.alloc_qubits(1)[0]
    return [zero]+handle['residual_middle']+[carry]


def release(b,handle):
    """After arithmetic reversal, release extra bits and restore addresses.

    Leaves the initially loaded 17 coefficient bits intact. Their later HMR
    phase belongs to the caller's usual address-only table repair pass.
    """
    data=handle['data'];inputs=handle['inputs'];address=handle['address']
    extra_outcomes=b.alloc_bits(3)
    for q,m in zip(handle['extra'],extra_outcomes):b.hmr(q,m)
    b.free(handle['extra'])
    for formula,m in zip(data['formulas'][:3],extra_outcomes):
        quadratic_measurement_repair(b,inputs,formula,m);b.free(m)
    restored=b.alloc_qubits(2)
    assert [q.id for q in restored]==[address[j].id for j in [5,6]]
    for j,formula in zip([5,6],data['formulas'][3:]):
        quadratic_xor(b,inputs,formula,address[j])
        b.push_condition(handle['address_outcomes'][j]);b.z(address[j]);b.pop_condition()
        b.free(handle['address_outcomes'][j])
    return handle['loaded']
