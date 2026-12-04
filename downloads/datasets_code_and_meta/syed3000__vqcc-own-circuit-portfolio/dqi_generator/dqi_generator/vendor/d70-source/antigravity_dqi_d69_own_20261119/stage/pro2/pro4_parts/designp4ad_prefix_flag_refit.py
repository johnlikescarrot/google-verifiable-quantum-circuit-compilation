# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Move the seven internal Key prefix flag toggles into their original measured phases."""
from contextlib import contextmanager
from functools import wraps
from pathlib import Path
from types import CellType, FunctionType
import hashlib
import sys

SLOTS = (17, 19, 21, 23, 25, 27, 29)
REPLACED_FUNCTIONS = ('reopen_full_repeated_key.emit_prefix (internal measured-flag handovers)',)
KEY_SHA = '5f766599bd1f666c54e65339a17d592b905634ae88fea999eafa9c6cd312c2a8'
PARTIAL_SHA = '48b7be0b2f1f88df3231f633bd5576ef06875504cd35bc90504ceec9367773fa'
INVERSE_SHA = '07b8fb3896912efc8f106b3879ca4163864533a206b2bcb0e29258a92323a124'
TOGGLE_SHA = '3a0cb9ca02e51a6c55ccc8000448f45fb2f59d55c8f0d35c99344a731fb89b11'
PACKET_SHA = 'f263c5078cc2c12af89ef0d4654cfd1dc722014a656d59e283054cdecbf8d83c'
OPTIONAL_SHA = '4768852de27928c7df792096d3ea02133673fb34a9ba0db2559a9332ebfe2bc8'

def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def measured_toggle(builder, value, flag):
    """The HMR of the incoming flag supplies the sign of its three-bit zero toggle."""
    assert len(value)==3 and len({*value,flag})==4
    outcome=builder.alloc_bits(1)
    builder.hmr(flag,outcome[0])
    builder.push_condition(outcome[0])
    builder.x(value)
    builder.ccz(value[0],value[1],value[2])
    builder.x(value)
    builder.pop_condition()
    return outcome

def return_mask(builder, outcome, original_mask):
    assert len(outcome)==len(original_mask)==1 and outcome[0]!=original_mask[0]
    builder.bit_store(original_mask,False)
    builder.cx(outcome,original_mask)
    builder.free(outcome)

def with_toggle(inverse, change):
    names=inverse.__code__.co_freevars
    cells=inverse.__closure__
    index=names.index('toggle_zero_three')
    toggle=cells[index].cell_contents
    assert toggle.__name__=='toggle_zero_three' and sha(toggle.__code__.co_filename)==TOGGLE_SHA
    assert inverse.__name__=='upgraded_inverse_with_zero' and sha(inverse.__code__.co_filename)==INVERSE_SHA
    replaced=cells[:index]+(CellType(change),)+cells[index+1:]
    fn=FunctionType(inverse.__code__, inverse.__globals__, inverse.__name__,inverse.__defaults__,replaced)
    fn.__kwdefaults__=inverse.__kwdefaults__
    assert fn.__code__ is inverse.__code__ and all(a is b for i,(a,b) in enumerate(zip(replaced,cells)) if i!=index)
    return fn

@contextmanager
def install(key,expected_source_sha256):
    assert sha(__file__)==expected_source_sha256 and sha(key.__file__)==KEY_SHA and sha(key.P.__file__)==PARTIAL_SHA
    before=key.emit_prefix;controller=key.Controller
    trace=dict(slots=[],next_slots=[],entry_live=[],linked_masks=0,prefix_calls=0,status='RUNNING_P4AD')
    @wraps(before)
    def prefix(builder,*args,**kwargs):
        changed=sys.modules['owned_submitted_reciprocal_extraction2068']
        assert sha(changed.__file__)==PACKET_SHA and changed.Controller is controller
        saved=controller.inverse_with_zero
        assert saved.__name__=='upgraded_inverse_with_zero'
        pending={};seen=[];active=[]
        def leaf(b,value,target):
            assert b is builder and len(active)==1
            slot,flag=active[0]
            assert flag==target and slot in SLOTS and slot not in pending
            n=b.num_allocated_qubits
            pending[slot]=(flag,measured_toggle(b,value,flag))
            assert b.num_allocated_qubits==n
            trace['entry_live'].append(n);trace['slots'].append(slot)
        replacement=with_toggle(saved,leaf)
        @wraps(saved)
        def invoke(b,z,flag,closed=False):
            frame=sys._getframe(1)
            if frame.f_code.co_name not in ('late_prefix','late_prefix_66b'):
                return saved(b,z,flag,closed)
            caller=frame.f_code.co_name
            assert sha(frame.f_code.co_filename)==(PACKET_SHA if caller=='late_prefix' else OPTIONAL_SHA)
            assert b is builder and not closed and not active
            while frame is not None and frame.f_code is not changed.extraction_prefix.__code__:
                frame=frame.f_back
            assert frame is not None
            slot=frame.f_locals['slot']
            assert slot==17+2*len(seen) and slot<=31
            seen.append(slot)
            if slot not in SLOTS:return saved(b,z,flag,closed)
            active.append((slot,flag))
            try:
                answer=replacement(b,z,flag,closed)
                assert slot in pending
                return answer
            finally:active.pop()
        controller.inverse_with_zero=invoke
        try:record=before(builder,*args,**kwargs)
        finally:
            assert controller.inverse_with_zero is invoke
            controller.inverse_with_zero=saved
        assert seen==[*SLOTS,31] and sorted(pending)==list(SLOTS)
        assert record['builder_id']==id(builder) and not record['closed']
        groups={g['slot']:g for g in record['extraction'].groups if g['late']}
        assert list(groups)==seen and groups[17]['local']['previous_mask'] is None
        destinations=[]
        for slot in SLOTS:
            signal,outcome=pending[slot]
            older=groups[slot]['local'];newer=groups[slot+2]['local']
            assert signal==older['flag'][0] and not older['closed'] and not newer['closed']
            assert not newer['first'] and newer['builder_id']==id(builder)
            destination=newer['previous_mask']
            destinations.append(destination[0])
            return_mask(builder,outcome,destination)
            trace['linked_masks']+=1;trace['next_slots'].append(slot+2)
        assert len(set(destinations))==len(SLOTS)
        trace['prefix_calls']+=1
        return record
    key.emit_prefix=prefix
    try:
        yield trace
        assert trace['prefix_calls']==1 and trace['slots']==list(SLOTS)
        assert trace['linked_masks']==len(SLOTS) and trace['next_slots']==[slot+2 for slot in SLOTS]
        trace['status']='PASS_P4AD_PREFIX_FLAG_REFIT'
    finally:
        assert key.emit_prefix is prefix
        key.emit_prefix=before
