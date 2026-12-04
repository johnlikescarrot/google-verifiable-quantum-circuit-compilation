"""Evaluate the fourth bulk-shear sample in a live local head coordinate."""
from functools import cache
import inspect


def install(module):
    from field_tensor import invert_binary_columns
    from tower_inverse import apply_inplace_linear

    @cache
    def coordinates():
        p1, g1 = module._headforms(1, 3)
        rows = tuple(p1) + tuple(g1)
        columns = [sum(((row >> k) & 1) << i for i, row in enumerate(rows)) for k in range(24)]
        return rows, invert_binary_columns(columns)

    def fourth(b, heads, output, terms, tensor, linear):
        from field_tensor import accumulate_product

        p0, g0, qg2 = module._a_parts(3)
        _, g2 = module._headforms(2, 3)
        ident = tuple(1 << k for k in range(12))
        basis, inv = coordinates()
        holder = heads[1]
        apply_inplace_linear(b, holder, basis)
        value, derivative = holder[:12], holder[12:]
        mul_b = tuple((l, module._pull_mask(g2, r), w) for l, r, w in terms)
        accumulate_product(b, value, heads[2], derivative, mul_b)
        linear(heads[0], output, g0)
        linear(heads[2], output, qg2)
        accumulate_product(b, heads[0], derivative, output, tensor(p0, ident))
        accumulate_product(b, value, heads[2], derivative, mul_b)
        apply_inplace_linear(b, holder, inv)

    f = module.bulk_cached_d70
    s = inspect.getsource(f)
    a = s.index('    if dirty_word12 is not None:\n        _a_fourth_dirty(temp')
    z = s.index('    if ep0_pair is not None:', a)
    s = s[:a] + '    _inplace_fourth(b, heads, temp, T12, _tensor, _linear)\n\n' + s[z:]
    # One qubit formerly used by the dirty method is no longer live.
    a = s.index('    if dirty_word12 is not None and fh == 24:\n')
    z = s.index('    aa = [', a)
    s = s[:a] + '    own = b.alloc_qubits(24)\n' + s[z:]
    env = {**vars(module), '_inplace_fourth': fourth}
    import linecache
    filename = '<owned-head-coordinate-shear>'
    linecache.cache[filename] = (len(s), None, s.splitlines(True), filename)
    module._inplace_fourth = fourth
    exec(compile(s, filename, 'exec'), env)
    module.bulk_cached_d70 = env[f.__name__]
    return fourth
