# Independent check of the external agent's identities, written from the report's statements only.
import random
MOD=0x1053; W=12
def mul(a,b):
    r=0
    while b:
        if b&1: r^=a
        a<<=1
        if a>>W: a^=MOD
        b>>=1
    return r
def pmul(a,b):
    o=[0]*(len(a)+len(b)-1)
    for i,x in enumerate(a):
        if x:
            for j,y in enumerate(b): o[i+j]^=mul(x,y)
    return o
def pmod(a,B):           # B monic, list low..high
    a=list(a); d=len(B)-1
    while len(a)>d:
        c=a.pop()
        if c:
            for k in range(d): a[len(a)-d+k]^=mul(c,B[k])
    return a+[0]*(d-len(a))
def fpow(x,k):
    r=1
    for _ in range(k): r=mul(r,x)
    return r
rng=random.Random(20261108); d=35; ok2=ok1=okw=okodd=0; N=40
for t in range(N):
    roots=rng.sample(range(1,1<<W),d); B=[1]
    for b in roots: B=pmul(B,[b,1])
    Bp=[B[i] if i%2==1 else 0 for i in range(1,d+1)]
    p=[0]*(2*d)
    for b in roots:
        x=1
        for k in range(2*d): p[k]^=x; x=mul(x,b)
    M=[[0]*d for _ in range(d)]
    for j in range(d):
        v=pmod([0]*j+Bp,B)
        for i in range(d): M[i][j]=v[i]
    Hh=[[B[i+j+1] if i+j+1<=d else 0 for j in range(d)] for i in range(d)]
    Tp=[[p[i+j] for j in range(d)] for i in range(d)]
    good=True
    for i in range(d):
        for j in range(d):
            s=0
            for k in range(d): s^=mul(Hh[i][k],Tp[k][j])
            good&=(s==M[i][j])
    ok2+=good
    C=[rng.randrange(1<<W) for _ in range(d)]
    A=pmod(pmul(C,Bp),B)
    # R1: C*B' = c_e*O + c_o*E (mod B) with G(y) lifted to y=x^2
    ce=C[0::2]; co=C[1::2]; E=B[0::2]; O=B[1::2]
    G1=pmul(ce,O); G2=pmul(co,E); G=[0]*max(len(G1),len(G2))
    for i,x in enumerate(G1): G[i]^=x
    for i,x in enumerate(G2): G[i]^=x
    lift=[0]*(2*len(G)-1)
    for i,x in enumerate(G): lift[2*i]=x
    ok1+=(pmod(lift,B)==A)
    # moments: w=T_p C equals the first d coefficients of A/B expanded in 1/x
    w=[0]*d
    for i in range(d):
        for j in range(d): w[i]^=mul(p[i+j],C[j])
    # series of A/B at infinity: long division of A*x^d by B
    num=[0]*d+A; q=[0]*d
    for n in range(2*d-1,d-1,-1):
        c=num[n]; q[n-d]=c
        if c:
            for k in range(d+1): num[n-d+k]^=mul(c,B[k])
    okw+=(list(reversed(q))==w)
    # even power sums are Frobenius images; odd e_k are triangular in p_odd
    okodd+=all(p[2*m]==mul(p[m],p[m]) for m in range(d))
print('R2 M=Hh_B*T_p',ok2,'/',N,'| R1',ok1,'/',N,'| T_p C = series coeffs of A/B',okw,'/',N,'| p_2m=p_m^2',okodd,'/',N)
# Frobenius remark in the report: does squaring the coefficients preserve the power sums?
roots=rng.sample(range(1,1<<W),d); s1=0; s2=0
for b in roots: s1^=b; s2^=mul(b,b)
print('p_1',s1,'p_1 after Frobenius twist',s2,'(report says preserved; true relation p_k -> p_k^2:',mul(s1,s1)==s2,')')
