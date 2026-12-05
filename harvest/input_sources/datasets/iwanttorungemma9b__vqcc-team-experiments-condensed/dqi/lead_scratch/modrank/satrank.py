# Exact SAT search: does (q,v_1..v_k)->(q v_1,...,q v_k) over GF(2^n) have rank R over GF(2)?
import sys, time, itertools
from pysat.solvers import Cadical153
n,k,R,poly=int(sys.argv[1]),int(sys.argv[2]),int(sys.argv[3]),int(sys.argv[4])
NK=n*k
def gmul(a,b):
    r=0
    while b:
        if b&1: r^=a
        b>>=1; a<<=1
        if a>>n&1: a^=poly
    return r
T={}
for i in range(n):
    for c in range(k):
        for j in range(n):
            p=gmul(1<<i,1<<j)
            for l in range(n):
                if p>>l&1: T[(i,c*n+j,c*n+l)]=1
nv=0; cls=[]
def new():
    global nv; nv+=1; return nv
A=[[new() for _ in range(n)] for _ in range(R)]
B=[[new() for _ in range(NK)] for _ in range(R)]
C=[[new() for _ in range(NK)] for _ in range(R)]
def AND(x,y):
    z=new(); cls.extend([[-z,x],[-z,y],[z,-x,-y]]); return z
def XOR_chain(vs,rhs):
    acc=vs[0]
    for v in vs[1:]:
        z=new(); cls.extend([[-z,acc,v],[-z,-acc,-v],[z,-acc,v],[z,acc,-v]]); acc=z
    cls.append([acc] if rhs else [-acc])
Y=[[[AND(B[r][j],C[r][l]) for l in range(NK)] for j in range(NK)] for r in range(R)]
for i in range(n):
    for j in range(NK):
        for l in range(NK):
            XOR_chain([AND(A[r][i],Y[r][j][l]) for r in range(R)],T.get((i,j,l),0))
# nonzero factors
for r in range(R):
    cls.append(A[r][:]); cls.append(B[r][:]); cls.append(C[r][:])
# lex order on a-vectors (a_r <= a_{r+1}) to break term permutations
for r in range(R-1):
    eqs=[]
    for i in range(n):
        x,y=A[r][i],A[r+1][i]
        cond=[-e for e in eqs]
        cls.append(cond+[-x,y])  # if equal so far then x<=y
        e=new(); cls.extend([[-e,-x,y],[-e,x,-y],[e,x,y],[e,-x,-y]]); eqs.append(e)
print('vars',nv,'clauses',len(cls),flush=True)
s=Cadical153(bootstrap_with=cls); t=time.time(); r=s.solve(); el=time.time()-t
print('RESULT',n,k,R,'SAT' if r else 'UNSAT','in %.1fs'%el,flush=True)
if r:
    m=set(x for x in s.get_model() if x>0)
    terms=[(sum((A[t][i] in m)<<i for i in range(n)),sum((B[t][j] in m)<<j for j in range(NK)),sum((C[t][l] in m)<<l for l in range(NK))) for t in range(R)]
    print(terms)
    chk={}
    for a,b,c in terms:
        for i in range(n):
            if a>>i&1:
                for j in range(NK):
                    if b>>j&1:
                        for l in range(NK):
                            if c>>l&1: chk[(i,j,l)]=chk.get((i,j,l),0)^1
    print('verified',{k for k,v in chk.items() if v}==set(T))
