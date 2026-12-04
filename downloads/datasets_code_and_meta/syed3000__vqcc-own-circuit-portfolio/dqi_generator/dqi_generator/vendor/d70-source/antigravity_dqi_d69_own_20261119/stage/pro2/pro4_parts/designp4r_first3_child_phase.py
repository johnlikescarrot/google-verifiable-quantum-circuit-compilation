# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Return the six first-three borrowed child-norm words with their exact graph phases."""
import ast
from collections import Counter
from contextlib import contextmanager
from functools import wraps
import hashlib,inspect
from pathlib import Path

PINS={'reopen_partial_repeated_key':'48b7be0b2f1f88df3231f633bd5576ef06875504cd35bc90504ceec9367773fa',
      'inverse_retained_norm_deferred':'8cb8eaee9312acc81a3048072ec3ddf721399ba8ccdd7eac94002f9d4ec2da46',
      'designp4p_inverse_graph_erasure':'01652bfd12d895d8bb7cd28461bd5d8d42aa87f4c6c0ac1e3decbc4d95fd9362'}
REPLACED_FUNCTIONS=('reopen_partial_repeated_key.first3_closing',)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def borrowed_implementation(graph):
    assert sha(graph.__file__)==PINS['designp4p_inverse_graph_erasure'] and graph.certificate()
    tree=ast.parse(Path(graph.__file__).read_text())
    funcs=[f for f in tree.body if isinstance(f,ast.FunctionDef) and f.name=='repay_graph']
    assert len(funcs)==1
    function=funcs[0]
    assert ast.dump(function.body[-1])==ast.dump(ast.parse('builder.free(inverse)').body[0])
    function.body.pop()
    # This is caller-owned storage. Its original owner keeps all six measured qubits.
    new=ast.Module(body=[function],type_ignores=[])
    ns=dict(graph.__dict__)
    exec(compile(new,graph.__file__,'exec'),ns)
    return ns['repay_graph']

def graph_call(implementation,builder,source,inverse,masks):
    before=builder.num_allocated_qubits;T=getattr(builder,'T',None)
    assert len(set(source)|set(inverse))==12 and len(set(masks))==6
    implementation(builder,source,inverse,masks)
    assert builder.num_allocated_qubits==before
    if T is not None:assert builder.T==T

def private_return(original,callback):
    assert original.__name__=='_inverse_with_bank' and original.__module__=='inverse_retained_norm_deferred'
    assert original.__closure__ is None and sha(inspect.getsourcefile(original))==PINS[original.__module__]
    text=inspect.getsource(original)
    old='    builder.hmr(child_norm, child_mask)\n    if not defer_child:'
    replacement="""    if defer_child:
        builder.hmr(child_norm, child_mask)
    else:
        _p4r_graph(builder, child_inverse, child_norm, child_mask)
    if not defer_child:"""
    assert text.count(old)==1
    revised=text.replace(old,replacement)
    checks=lambda t:Counter(ast.dump(n) for n in ast.walk(ast.parse(t)) if isinstance(n,(ast.Assert,ast.Raise)))
    assert checks(text)==checks(revised)
    ns=dict(original.__globals__,_p4r_graph=callback)
    exec(compile(revised,'<P4R scoped first-three inverse return>','exec'),ns)
    out=ns[original.__name__]
    assert inspect.signature(out)==inspect.signature(original)
    return out

@contextmanager
def install(key,graph,expected_source_sha256,*,expected_calls=6):
    import inverse_retained_norm_deferred as M
    partial=key.P
    assert sha(__file__)==expected_source_sha256
    assert sha(M.__file__)==PINS[M.__name__] and sha(partial.__file__)==PINS[partial.__name__]
    old=partial.first3_closing;inverse=M._inverse_with_bank;prefix=partial.first3_prefix
    assert old.__module__==partial.__name__ and inverse.__module__==M.__name__
    implementation=borrowed_implementation(graph)
    record=dict(calls=0,first3_returns=0,entry_live=[],status='RUNNING_P4R_FIRST3_GRAPH')
    def callback(b,x,y,m):
        record['entry_live'].append(b.num_allocated_qubits)
        graph_call(implementation,b,x,y,m)
        record['calls']+=1
    active=private_return(inverse,callback)
    @wraps(old)
    def first3(*args,**kwargs):
        assert M._inverse_with_bank is inverse
        prev=record['calls']
        M._inverse_with_bank=active
        try:
            result=old(*args,**kwargs)
        finally:
            assert M._inverse_with_bank is active
            M._inverse_with_bank=inverse
        assert record['calls']-prev==expected_calls
        record['first3_returns']+=1
        return result
    partial.first3_closing=first3
    try:
        yield record
        assert record['calls']==expected_calls and record['first3_returns']==1
        record['status']='PASS_P4R_FIRST3_CHILD_NORM_GRAPH'
    finally:
        assert partial.first3_closing is first3 and partial.first3_prefix is prefix and M._inverse_with_bank is inverse
        partial.first3_closing=old
