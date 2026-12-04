# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Repay the terminal Key controller's flag on its original endpoint measurement record."""
from contextlib import contextmanager
from functools import wraps
from pathlib import Path
import hashlib
import sys

REPLACED_FUNCTIONS=('reopen_full_repeated_key.emit_prefix (terminal flag and endpoint mask receiver)',)
HELPER_SHA='533a1ad5b41b8301a7a85ac68b1f67b9987e7ed509a647400a5bd54b7cd420ab'
LOCAL_SHA='44452fdfedfb16cd360ecdf11b7ab5a7dcef7d65964feb36043ce73119a6d40b'
ENDPOINT_SHA='7ad753264a71c9c0d1a6c61d76305f9007d8dbb07010d82ec1fca4b4e8822201'
WRAPPER_SHA='382c8cb276334ada6f98d24588dfd1d4c19e570caa38b9728dc93e97c396d86f'

def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def terminal_toggle(builder,word,flag,helper):
    assert len(word)==3 and len(set([*word,flag]))==4
    measured=builder.alloc_bits(1)
    builder.hmr(flag,measured[0])
    builder.push_condition(measured[0])
    builder.x(word)
    builder.ccz(*word)
    builder.x(word)
    builder.pop_condition()
    return measured

def terminal_record(builder,outcome,destination,helper):
    assert len(outcome)==len(destination)==1 and outcome[0]!=destination[0]
    builder.bit_store(destination,False)
    builder.cx(outcome,destination)
    builder.free(outcome)

@contextmanager
def install(key,helper,expected_source_sha256):
    assert sha(__file__)==expected_source_sha256 and sha(helper.__file__)==HELPER_SHA
    assert sha(key.__file__)==helper.KEY_SHA and sha(key.P.__file__)==helper.PARTIAL_SHA
    wrapper=key.P.Base.Local;local=wrapper.Base
    assert sha(wrapper.__file__)==WRAPPER_SHA and sha(local.__file__)==LOCAL_SHA
    assert sha(local.E.__file__)==ENDPOINT_SHA and wrapper.prefix.__globals__['Base'] is local
    before=key.emit_prefix
    events=dict(prefix_calls=0,terminal_sites=0,endpoint_records=0,entry_live=[],endpoint_live=[],status='RUNNING_P4AE')
    @wraps(before)
    def prefix(builder,*args,**kwargs):
        changed=sys.modules['owned_submitted_reciprocal_extraction2068']
        assert sha(changed.__file__)==helper.PACKET_SHA and changed.Controller is key.Controller
        late=changed.late_prefix;extract=local.extract_prefix;erase=local.E.erase_tail
        assert sha(late.__code__.co_filename) in (helper.PACKET_SHA,helper.OPTIONAL_SHA)
        import endpoint_frobenius_pair_deferred_inverse as early
        assert sha(early.__file__)=='1b885516e8c2697419098b0b53844d743672b112de98622e5ce6766e2edafbd6'
        assert extract is early.extract_prefix_early_retirement and early.E is local.E
        assert erase.__module__==local.E.__name__ and erase.__name__=='erase_tail'
        # The enclosing internal-handover part constructs its own private
        # closure from this function. Change the pinned original cell only
        # while the independent, terminal call is actually executing.
        inverse=key.Controller.inverse_with_zero
        assert inverse.__name__=='upgraded_inverse_with_zero' and sha(inverse.__code__.co_filename)==helper.INVERSE_SHA
        cell=inverse.__closure__[inverse.__code__.co_freevars.index('toggle_zero_three')]
        old=cell.cell_contents
        assert old.__name__=='toggle_zero_three' and sha(old.__code__.co_filename)==helper.TOGGLE_SHA
        pending=[];received=[];records=[]
        def observed(b,value,target):
            assert b is builder and cell.cell_contents is observed and not pending
            n=b.num_allocated_qubits
            outcome=terminal_toggle(b,value,target,helper)
            assert b.num_allocated_qubits==n
            pending.append((target,outcome))
            events['entry_live'].append(n);events['terminal_sites']+=1
        @wraps(late)
        def prefix_site(b,N,D,Z,previous,following=(),first=False):
            if first or len(following):return late(b,N,D,Z,previous,following,first)
            frame=sys._getframe(1)
            assert frame.f_code is changed.extraction_prefix.__code__ and frame.f_locals['slot']==31
            assert b is builder and cell.cell_contents is old and not pending
            cell.cell_contents=observed
            try:out=late(b,N,D,Z,previous,following,first)
            finally:
                assert cell.cell_contents is observed
                cell.cell_contents=old
            assert len(pending)==1 and out['flag'][0]==pending[0][0] and not out['closed']
            return out
        @wraps(extract)
        def endpoint(b,first,second,old_tail):
            assert b is builder and len(pending)==1 and not received and local.E.erase_tail is erase
            flag,measurement=pending[0]
            assert len(old_tail)==1 and old_tail[0]==flag
            def tap(builder2,signal):
                assert builder2 is b and sys._getframe(1).f_code is extract.__code__
                result=erase(builder2,signal)
                if not records:assert len(signal)==1 and signal[0]==flag
                records.append((signal[0],result))
                return result
            local.E.erase_tail=tap
            try:out=extract(b,first,second,old_tail)
            finally:
                assert local.E.erase_tail is tap
                local.E.erase_tail=erase
            assert len(records)==2 and out['old_tail_mask'] is records[0][1] and out['f0_mask'] is records[1][1]
            n=b.num_allocated_qubits
            terminal_record(b,measurement,out['old_tail_mask'],helper)
            assert b.num_allocated_qubits==n
            events['endpoint_records']+=1;events['endpoint_live'].append(n)
            received.append(out['old_tail_mask']);pending.clear()
            return out
        changed.late_prefix=prefix_site;local.extract_prefix=endpoint
        try:out=before(builder,*args,**kwargs)
        finally:
            assert changed.late_prefix is prefix_site and local.extract_prefix is endpoint and cell.cell_contents is old
            changed.late_prefix=late;local.extract_prefix=extract
            assert local.E.erase_tail is erase
        assert not pending and len(received)==1 and out['local']['extraction']['old_tail_mask'] is received[0]
        events['prefix_calls']+=1
        return out
    key.emit_prefix=prefix
    try:
        yield events
        assert events['prefix_calls']==events['terminal_sites']==events['endpoint_records']==1
        events['status']='PASS_P4AE_TERMINAL_FLAG_REFIT'
    finally:
        assert key.emit_prefix is prefix
        key.emit_prefix=before
