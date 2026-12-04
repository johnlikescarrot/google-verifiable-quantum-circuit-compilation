from bank_kernel import *
def run():
    tests=[(28382,28636),(28428,28618),(28452,28618),(28523,28636),(28572,28618),(28587,28618),(28610,28618),(28428,28693),(28523,28718)]
    mat,F=collect_all({28376}|{a for a,b in tests}|{b for a,b in tests}|{b+1 for a,b in tests})
    begin=28376;initial,cl=mat[begin]
    for src,end in tests:
        A,B,T=scan.parse_line(P[src-1]).qs;Q=mat[src][0]
        alt=execute(initial,begin,end,{src:Q[A]&Q[B]},F,cl)
        a,b,t=scan.parse_line(P[end-1]).qs;delta=alt[t]^mat[end+1][0][t]
        idx=[0,7,9,10,12,13,14,15,16,17,18,19,20,21,26,27,28,29,30,31,32,33,34,35,37,38,39,40,41]
        idx=[i for i in idx if i!=t and alt[i]!=0]
        k={i:alt[i]for i in idx}
        B=basis(k,F);s=B.sol(delta)
        print(src,end,'fix',None if s is None else (len(decompose(s)['pairs']),decompose(s) if len(s)<15 else len(s)),flush=True)
if __name__=='__main__':run()
