# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Install the additional checked public four-site queries behind a separate selector."""
from contextlib import contextmanager
import hashlib
from pathlib import Path
P4T_SHA='a5fe106083e2ed4df55525e4f4627979b1bf242242e8d135d43ea8acb2cfdbf9'
WITNESSES={6: (12766269, (0, 1, 3, 4), 8413397, 6969349, 14882608, 1), 20: (14892692, (0, 1, 5, 3), 8816238, 4003647, 12522658, 1), 272: (12540948, (0, 1, 2, 5), 13039648, 1824030, 14423232, 1), 360: (9916632, (0, 1, 3, 6), 12904698, 14132203, 7251933, 1), 1128: (12084467, (0, 1, 4, 3), 4251445, 12659895, 4812276, 1), 1146: (10016294, (0, 1, 5, 7), 3674865, 6396991, 14497477, 1), 1710: (15030321, (0, 1, 3, 13), 12117578, 8931592, 3422957, 1), 1992: (12939553, (0, 1, 2, 6), 5068708, 9918272, 3893610, 1), 2794: (4147123, (0, 1, 4, 5), 1099196, 14148462, 1633030, 1), 3650: (10064399, (0, 1, 2, 11), 7351306, 10636822, 5758926, 1)}
EXPECTED={6: 16, 20: 12, 272: 12, 360: 4, 1128: 4, 1146: 4, 1710: 2, 1992: 2, 2794: 2, 3650: 2}
REPLACED_FUNCTIONS=('reopen_partial_repeated_key.tensor (ten additional public connections)',)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
@contextmanager
def install(key,factory,expected_source_sha256):
    partial=key.P
    assert sha(__file__)==expected_source_sha256 and sha(factory.__file__)==P4T_SHA
    assert sha(partial.__file__)==factory.PARTIAL_PIN and set(WITNESSES).isdisjoint(factory.WITNESSES)
    old=partial.tensor;pair=partial.pair_query
    assert pair.__globals__['tensor'] is old and old.__module__ in (partial.__name__,factory.__name__)
    tables={q:factory.build_terms(partial,q,w) for q,w in WITNESSES.items()}
    assert all(len(ts)==183 for ts in tables.values())
    counts=dict.fromkeys(tables,0)
    rec=dict(calls=counts,terms={q:len(t) for q,t in tables.items()},status='RUNNING_P4U_QUERY')
    def choose(h):
        q=partial.F.invert(h) if h else None
        if q not in tables:return old(h)
        counts[q]+=1
        return tables[q]
    partial.tensor=choose
    try:
        yield rec
        assert counts==EXPECTED and sum(counts.values())==60
        rec['status']='PASS_P4U_LIFTED_QUERY_TENSORS'
    finally:
        assert partial.tensor is choose and partial.pair_query is pair
        partial.tensor=old

