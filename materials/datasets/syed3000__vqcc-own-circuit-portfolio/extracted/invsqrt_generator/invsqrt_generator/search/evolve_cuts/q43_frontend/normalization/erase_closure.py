"""Bound complete inverse-root cleanup by intersecting available truth charts."""
from itertools import combinations
import json
from garbage import C, H, derive, parse_trace

def extend(chart, values, degree):
    polys=C(chart.g)
    for n in range(2,degree+1):
        for tup in combinations(chart.g[1:],n):
            v=tup[0]
            for z in tup[1:]:v &= z
            polys.add(v)
    mix=C(polys.g)
    out=C(chart.g)
    for v in values.g:
        w=mix.reduce(v)
        if w is None:
            mix.add(v)
        else:
            coeff=w >> len(polys.g)
            lhs=v
            for j,t in enumerate(mix.g[len(polys.g):]):
                if (coeff>>j)&1:lhs ^= t
            out.add(lhs)
    return out

def closure(seed,values,degree):
    state=C(seed.g); path=[len(state.g)]
    while True:
        dest=extend(state,values,degree);path.append(len(dest.g))
        if len(dest.g)==len(state.g):return dest,path
        state=dest

if __name__=='__main__':
    x,_,_,_,_,data=derive(3);s=C([x.g[0]]+data); results=[]
    for line in (H/'inverse3_many.log').read_text().splitlines():
        if not line.startswith('SOLUTION'): continue
        gs=parse_trace(line);W=C(s.g+[r[-1]for r in gs])
        assert all(W.reduce(z) is not None for z in x.g)
        item={'trial':int(line.split()[1]),'rank':len(W.g)}
        state,seq=closure(x,W,2);item['quad']=seq
        for deg in (3,4,5,6):
            _,seq=closure(state,W,deg);item[str(deg)]=seq
        print(item);results.append(item)
    (H/'erasure_bounds.json').write_text(json.dumps(results,indent=1)+'\n')
