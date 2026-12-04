from park import *
N=65536;R={}
def f(i,o,q,b,rec,m,one):
 if i!=17762:return
 a=m&b[8003];q=[v&a for v in q]
 for k in range(43):
    z=fit(q,k,a)
    if z is None:continue
    print(k,qrnk(z),len(z),z,flush=True);R[k]=z
scan.run(N,17761,f);(H/'phase_scratch.json').write_text(json.dumps(R))
