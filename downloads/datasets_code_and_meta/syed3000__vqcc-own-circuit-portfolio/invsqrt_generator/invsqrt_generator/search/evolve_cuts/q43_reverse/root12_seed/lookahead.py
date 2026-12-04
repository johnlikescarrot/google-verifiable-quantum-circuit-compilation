"""Find arithmetic already computed before each root digit needs to be physically restored."""
from inverse_care import *
def run():
 gs=[r for r in range(28174,28362)if p[r-1].startswith('CCX')]
 late=[r for r in range(28367,29174)if p[r-1].startswith('CCX')]
 mat,F=collect_all(set(gs+late+[28174,28262,28362,29174]));before=mat[28174][0];end=mat[28362][0];lib=[]
 # Up to row29174, q37,38,39 only serve in diagonal gates after root-class conversion.
 for row in late:
    q=mat[row][0];x,y,_=scan.parse_line(p[row-1]).qs
    if x in (37,38,39) or y in (37,38,39):continue
    lib.append((row,(x,y),q[x]&q[y]))
 print('extra independent roots arithmetic',len(lib))
 for row in gs:
    flip=sim(before,28174,28361,row);q=mat[row][0];g=scan.parse_line(p[row-1]);prod=q[g.qs[0]]&q[g.qs[1]]
    care=reduce(int.__or__,[end[j]^flip[j]for j in [37,38,39]])
    B=Basis();B.add(F&care,())
    for k in [0,9,10,12,13,14,15,16,17,18,19,20,21,26,27,28,29,31,33,34,35,37,38,39,40,41]:
        if k!=g.qs[2]:B.add(q[k]&care,(k,))
    for rr,g,t in lib:B.add(t&care,('future',rr))
    print(row,B.sol(prod&care))
 # Check direct address availability as columns in the *entire* later bank.
 for r in [28174,28262]:
    q=mat[r][0];keep=[0,9,10,12,13,14,15,16,17,18,19,20,21,26,27,28,29,31,33,34,35,37,38,39,40,41]
    B=basis({j:q[j]for j in keep},F,1)
    for rr,g,t in lib:B.add(t,('future',rr))
    print('addr',r,[B.sol(end[j])for j in (38,39)])
if __name__=='__main__':run()
