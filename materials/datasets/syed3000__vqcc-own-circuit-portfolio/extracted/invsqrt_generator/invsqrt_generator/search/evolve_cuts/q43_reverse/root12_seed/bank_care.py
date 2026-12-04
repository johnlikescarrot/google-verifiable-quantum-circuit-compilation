from bank_kernel import *
def run():
    begin,end=28376,28732
    t,F=collect_all(set(GATES)|{begin,end});q,cl=t[begin];nom=t[end][0]
    live=[7,9,10,13,15,19,20,26,28,30,31,32,33,34,35,40,41];old=[]
    for r in GATES:
        op=scan.parse_line(P[r-1]);a,b,c=op.qs;src=t[r][0];z=src[a]&src[b]
        alt=execute(q,begin,end,{r:F},F,cl);care=reduce(int.__or__,[x^y for x,y in zip(alt,nom)])
        B=Basis();B.add(F&care,())
        for j,y in enumerate(src):
            if j!=c and j in live:B.add(y&care,(j,))
        direct=B.sol(z&care)
        for row,d in old:B.add(d&care,('old',row))
        cross=B.sol(z&care)
        print(r,'roots',care.bit_count(),'omissions',int((care&z).bit_count()),'direct',direct,'cross',cross)
        old.append((r,z))
if __name__=='__main__':run()
