from tolerated import *
def run():
 rows=[r for r in range(28174,28362)if p[r-1].startswith('CCX')];mat,F=collect_all(set(rows+[28174,28362]));before=mat[28174][0];end=mat[28362][0]
 assert sim(before,28174,28361)==end
 for row in rows:
    flip=sim(before,28174,28361,row);q=mat[row][0];g=scan.parse_line(p[row-1]);prod=q[g.qs[0]]&q[g.qs[1]]
    print(row,end=' ')
    for outputs in [(37,38,39),(38,),(39,)]:
        care=reduce(int.__or__,[a^b for j,(a,b)in enumerate(zip(end,flip))if j in outputs]);b=Basis();b.add(F&care,())
        for k in [0,9,10,12,13,14,15,16,17,18,19,20,21,26,27,28,29,31,33,34,35,37,38,39,40,41]:
            if k!=g.qs[2]:b.add(q[k]&care,(k,))
        z=b.sol(care&prod);print((care.bit_count(),None if z is None else z),end=' ')
    print()
if __name__=='__main__':run()
