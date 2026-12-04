"""Replace each pair of bare polynomial border coefficients by one grouped tensor."""
from functools import wraps
import sys
import kickmix as km
from paired_converter import scheme


def install(module,ledger):
    import monic_forney as mf
    from tower_inverse import xor_product
    from field_tensor import accumulate_product
    originals=(mf.lower_border,mf.upper_border)
    def bind(trans):
        original=originals[trans]
        @wraps(original)
        def emit(b,B,rhss):
            if len(rhss)!=2 or len(B)<3:
                return original(b,B,rhss)
            C=list(B[:-1])
            ledger.append((trans,len(C)))
            heads=km.array([*rhss[0][-1],*rhss[1][-1]])
            for i in range(0,len(C)-1,2):
                coeff=km.array([*C[i],*C[i+1]])
                ports=km.array([q for j in (i,i+1) for r in rhss for q in r[j]])
                if trans:accumulate_product(b,coeff,ports,heads,scheme(True))
                else:accumulate_product(b,coeff,heads,ports,scheme(False))
            if len(C)%2:
                for r in rhss:
                    if trans:xor_product(b,C[-1],r[len(C)-1],r[-1])
                    else:xor_product(b,C[-1],r[-1],r[len(C)-1])
        return emit
    repl=bind(False),bind(True)
    for m in list(sys.modules.values()):
        if m is None:continue
        for trans,name in enumerate(('lower_border','upper_border')):
            if vars(m).get(name) is originals[trans]:setattr(m,name,repl[trans])
