"""Compress the seed-parity comparator using care-set affine tails in the live post-product layout."""
exec(open(__file__.replace('tailfit.py','sigma.py')).read().split('for ids in')[0])
a=c&511;b=((c>>3)&511)^256;negative=s<0;gt=a>b
assert np.array_equal(((c>>12)^(c>>11)^(negative.astype(int)*((c>>9)^gt)))&1,s&1)
P={k:x for k,x in V.items() if k.startswith(('C','w')) or k.startswith('v') and int(k[1:])>=5}
for gb in range(9):
    tie=negative& ((a>>gb)==(b>>gb))
    B=Basis();z=pk(tie);B.add(z,'1')
    for k,x in P.items():B.add(z&x,k)
    sol=B.sol(pk(gt)&z)
    print(gb,'high tests',9-gb,'tail count',tie.sum(),'sol',sol)
