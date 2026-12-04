# Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0. Credits: Syed Asad Ali, working with a team of AI agents (GPT-6 Astra Pro, Gemini 4 Argon, Fable 5.2, Mythos 5.2 and Opus 5.5), with Claude Science supporting the research.
"""Consume a reciprocal product with eleven real helpers and keep the source intact."""
from contextlib import contextmanager
import hashlib
from pathlib import Path
import sys


PINS = {
    'last_seed_closing': '1e8fb0c9002d9a8dba959da83915dbb14807ab5f583327f823943d21829d687a',
    'endpoint_fold_puncture': 'e7f859e3febc7703f80fd3f3957c56b47a524ddf104948060b371862615e7107',
    'reciprocal_coordinate_puncture10': 'd067875d796d94779bd33230e9b788fa64abd6d667da2055537006fdaa8f8a31',
    'mux': 'f4486a7ece4c4d606f2a065ef539b51449ddbf721f9555502778868ecce1c9b8',
}


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def ids(wires):
    return [w.id for w in wires]


class Helpers:
    """Trace the actual builder's allocation peak, including allocations inside the product."""
    def __init__(self, builder):
        self.builder = builder
        self.peak = builder.num_allocated_qubits
        self.requests = []

    def __getattr__(self, name):
        return getattr(self.builder, name)

    def alloc_qubits(self, count):
        wires = self.builder.alloc_qubits(count)
        self.requests.append(count)
        self.peak = max(self.peak, self.builder.num_allocated_qubits)
        return wires


def consume_full(builder, record, word, mux):
    import kickmix as km
    assert record.builder_id == id(builder) and not record.restored and not record.temporary_live
    assert len(word) == 12 and len(set((*word, *record.source, *record.reciprocal))) == 36
    entry = builder.num_allocated_qubits
    start = getattr(builder, 'T', None)
    helper = Helpers(builder)
    record.temporary_live = True
    try:
        mask = mux.consume(helper, word, km.array(record.reciprocal))
    finally:
        record.temporary_live = False
    assert helper.requests == [1, 1, 10] and helper.peak == entry + 11
    assert builder.num_allocated_qubits == entry and len(set(mask)) == len(mask) == 12
    raw = None if start is None else builder.T - start
    assert raw in (None, 44)
    return mask, dict(target=ids(word), entry=entry, peak=helper.peak,
                      real_helpers=11, raw_T=raw, mask_bits=len(mask))


class Dispatch:
    def __init__(self, original, mux, caller, scope):
        self.original = original
        self.mux = mux
        self.caller = caller
        self.scope = scope
        self.sites = {}
        self.records = {}
        self.seen = 0

    def __getattr__(self, name):
        return getattr(self.original, name)

    def erase(self, builder, source, reciprocal):
        frame = sys._getframe(1)
        assert frame.f_code is self.caller.__code__
        named_source = frame.f_locals['source' if self.scope == 'last_seed' else 'c']
        assert tuple(named_source) == tuple(source) and tuple(frame.f_locals['reciprocal']) == tuple(reciprocal)
        assert len(source) == len(reciprocal) == 12 and len(set((*source, *reciprocal))) == 24
        self.seen += 1
        entry = builder.num_allocated_qubits
        physical = dict(ordinal=self.seen, entry=entry, source=ids(source), reciprocal=ids(reciprocal))
        for site in self.sites.values():
            site['caller_observations'].append(physical.copy())
        if self.seen not in self.sites:
            return self.original.erase(builder, source, reciprocal)
        assert entry == 879
        site = self.sites[self.seen]
        row = dict(**physical, products=[], repaid_targets=[], source_restore_T=0)
        site['events'].append(row)
        record = self.original.Record(id(builder), tuple(source), tuple(reciprocal))
        self.records[id(record)] = (record, row, {})
        return record

    def consume(self, builder, record, word):
        if id(record) not in self.records:
            return self.original.consume(builder, record, word)
        owner, row, pending = self.records[id(record)]
        assert owner is record
        mask, result = consume_full(builder, record, word, self.mux)
        assert tuple(mask) not in pending
        pending[tuple(mask)] = tuple(word)
        row['products'].append(result)
        return mask

    def restore(self, builder, record):
        if id(record) not in self.records:
            return self.original.restore(builder, record)
        owner, row, pending = self.records[id(record)]
        assert owner is record and not record.restored and not record.temporary_live
        assert record.builder_id == id(builder) and len(pending) == len(row['products'])
        record.restored = True

    def pay_mask(self, builder, record, word, mask):
        if id(record) not in self.records:
            return self.original.pay_mask(builder, record, word, mask)
        owner, row, pending = self.records[id(record)]
        assert record is owner and record.restored and pending.pop(tuple(mask)) == tuple(word)
        self.original.pay_mask(builder, record, word, mask)
        row['repaid_targets'].append(ids(word))
        if not pending:
            del self.records[id(record)]


@contextmanager
def site(mux, scope, ordinal, products, part):
    import endpoint_fold_puncture as fold
    import last_seed_closing as last
    import reciprocal_coordinate_puncture10 as single
    module, caller, total = (last, last.closing, 2) if scope == 'last_seed' else (fold, fold.core_closing, 1)
    assert scope in ('last_seed', 'fold') and 1 <= ordinal <= total
    assert all(digest(m.__file__) == PINS[m.__name__] for m in (module, single))
    assert digest(mux.__file__) == PINS['mux']
    prior = module.Puncture
    dispatch = Dispatch(single, mux, caller, scope) if prior is single else prior
    assert isinstance(dispatch, Dispatch) and dispatch.original is single and dispatch.caller is caller
    assert dispatch.mux is mux and dispatch.seen == 0 and ordinal not in dispatch.sites
    assert caller.__globals__['Puncture'] is prior
    record = dict(scope=scope, selected=ordinal, products=products, events=[], caller_observations=[],
                  status='RUNNING_' + part, restored=False)
    dispatch.sites[ordinal] = record
    module.Puncture = dispatch
    try:
        yield record
        assert not dispatch.records and dispatch.seen == total
        observed = record['caller_observations']
        assert len(observed) == total and [r['ordinal'] for r in observed] == list(range(1, total + 1))
        row, = record['events']
        assert all(row[k] == observed[ordinal-1][k] for k in observed[ordinal-1])
        assert len(row['products']) == products and row['repaid_targets'] == [x['target'] for x in row['products']]
        assert all(x['entry'] == 879 and x['peak'] == 890 for x in row['products'])
        record['status'] = 'PASS_' + part + '_FULL_SOURCE_ENDPOINT'
    finally:
        assert module.Puncture is dispatch and dispatch.sites.pop(ordinal) is record
        if prior is single:
            assert not dispatch.sites
            module.Puncture = single
        record['restored'] = module.Puncture is prior
        assert record['restored']
