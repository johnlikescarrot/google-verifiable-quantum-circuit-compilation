"""Keep the fourth B sample in the live head until the A measurements retire."""
from functools import cache
import inspect
import linecache


def install(module):
    from field_tensor import accumulate_product, invert_binary_columns
    from tower_inverse import apply_inplace_linear

    @cache
    def coordinates():
        p, g = module._headforms(1, 3)
        rows = tuple(p) + tuple(g)
        columns = [sum(((row >> k) & 1) << i for i,row in enumerate(rows)) for k in range(24)]
        return rows, invert_binary_columns(columns)

    def fourth(b, heads, output, terms, tensor, linear):
        p0,g0,qg2 = module._a_parts(3)
        _,g2 = module._headforms(2,3)
        rows,inv = coordinates()
        holder = heads[1]; value,deriv = holder[:12],holder[12:]
        mul = tuple((l,module._pull_mask(g2,r),w) for l,r,w in terms)
        apply_inplace_linear(b,holder,rows)
        accumulate_product(b,value,heads[2],deriv,mul)
        linear(heads[0],output,g0)
        linear(heads[2],output,qg2)
        accumulate_product(b,heads[0],deriv,output,tensor(p0,tuple(1<<i for i in range(12))))

        def release(park=None):
            if park is not None:
                b.cx(deriv,park)
            accumulate_product(b,value,heads[2],deriv,mul)
            apply_inplace_linear(b,holder,inv)
        return release

    f=module.bulk_cached_d70
    s=inspect.getsource(f)
    a=s.index('    if dirty_word12 is not None:\n        _a_fourth_dirty(temp')
    z=s.index('    if ep0_pair is not None:',a)
    s=s[:a]+'    release_fourth = _park_fourth(b, heads, temp, T12, _tensor, _linear)\n\n'+s[z:]
    a=s.index('    if dirty_word12 is not None and fh == 24:\n')
    z=s.index('    aa = [',a)
    s=s[:a]+'    own = b.alloc_qubits(24)\n'+s[z:]
    a=s.index('    for j in range(4):\n        m = masks')
    s=s[:a]+'    release_fourth(aa[3])\n'+s[a:]
    a=s.index('    for j in range(3):\n        _b_sample(j, aa[j], erase=False)')
    z=s.index('    for j in range(4):',a)
    start='''    for j in (0, 1):
        _b_sample(j, aa[j], erase=False)
    b.cx(aa[0], aa[2])
    b.cx(aa[1], aa[2])
    b.cx(aa[3], aa[2])

'''
    s=s[:a]+start+s[z:]
    a=s.index('    b.cx(aa[2], aa[3])',a+len(start));z=s.index('    b.free(masks)',a)
    finish='''    b.cx(aa[3], aa[2])
    b.cx(aa[1], aa[2])
    b.cx(aa[0], aa[2])
    for j in (0, 1, 3):
        _b_sample(j, aa[j], erase=True)
'''
    s=s[:a]+finish+s[z:]
    name='<retained-head-fourth>'
    linecache.cache[name]=(len(s),None,s.splitlines(True),name)
    module._park_fourth=fourth
    env={**vars(module)}
    exec(compile(s,name,'exec'),env)
    module.bulk_cached_d70=env[f.__name__]


def install_deferred(module):
    import deferred_bulk
    f=module.bulk_cached_d70
    s=inspect.getsource(f)
    debt=deferred_bulk.BulkDebt()
    a=s.index('    masks = b.alloc_bits(48)')
    s=s[:a]+'    returning = _debt.repay(b, heads, aa)\n'+s[a:]
    a=s.index('    release_fourth(aa[3])')
    s=s[:a]+'''    if not returning:
        release_fourth()
        _debt.preserve(heads, masks)
        b.free(own)
        return
'''+s[a:]
    env={**vars(module),'_debt':debt}
    exec(compile(s,'<retained-head-debt>','exec'),env)
    module.bulk_cached_d70=env[f.__name__]
    return debt
