"""Repay the forward four-word cubic HMR debt at the matching return shear."""
from __future__ import annotations

import inspect


class BulkDebt:
    def __init__(self):
        self.held = None
        self.repayments = 0

    def repay(self, b, heads, values):
        if self.held is None:
            if self.repayments:
                raise RuntimeError('Unexpected third three-head shear')
            return False
        owners, mask = self.held
        if owners != tuple(tuple(word) for word in heads):
            raise ValueError('The return does not own the forward heads')
        for j, word in enumerate(values):
            b.cz(mask[12*j:12*j+12], word)
        b.free(mask)
        self.held = None
        self.repayments += 1
        return True

    def preserve(self, heads, mask):
        if self.held is not None or len(mask) != 48:
            raise ValueError('Invalid open HMR debt')
        self.held = tuple(tuple(word) for word in heads), mask


def install(module):
    function = module.bulk_cached_d70
    source = inspect.getsource(function)
    measure = '    masks = b.alloc_bits(48)\n'
    observed = '        b.hmr(word, masks[12 * j : 12 * j + 12])\n'
    if source.count(measure) != 1 or source.count(observed) != 1:
        raise ValueError('Unexpected upstream bulk measurement schedule')
    debt = BulkDebt()
    source = source.replace(measure, '    returning = _bulk_debt.repay(b, heads, aa)\n' + measure)
    source = source.replace(observed, observed + '''
    if not returning:
        _bulk_debt.preserve(heads, masks)
        b.free(own)
        return
''')
    env = {**vars(module), '_bulk_debt': debt}
    exec(compile(source, function.__code__.co_filename, 'exec'), env)
    module.bulk_cached_d70 = env[function.__name__]
    return debt
