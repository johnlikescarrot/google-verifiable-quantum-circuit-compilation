"""Measurement-assisted multi-control word selection with classical carry predicates."""
from carry import *
from math import inf
from functools import cache
def op(name,*q):return name+(' '+' '.join('q'+str(x) for x in q) if q else '')
@cache
def plan(phase,n,w):
    if n<=(3 if phase else 2):return (float(n==(3 if phase else 2)),0)
    # Fully dirty ladder as a base alternative; input states are restored exactly.
    best=(float(4*((n-1 if phase else n)-2)), -1)
    if w>0:
        for j in range(2,n):
            x=plan(False,j,w-1)[0]+plan(phase,n-j+1,w-1)[0]+0.5*plan(True,j,w)[0]
            if x<best[0]:best=x,j
    return best
class Gadgets:
    def __init__(self):self.bid=400
    def new(self):self.bid+=1;return self.bid
    def dirty(self,cs,dst,phase):
        if phase:
            n=len(cs);dst=cs[-1];cs=cs[:-1]
        n=len(cs);borrow=[q for q in range(39) if q not in cs and q!=dst][:n-2]
        # For a phase, use a final CCZ instead of CCX; phase terms commute through the restored ladder.
        last=op('CCZ' if phase else 'CCX',borrow[-1],cs[-1],dst)
        chain=[op('CCX',borrow[i-1],cs[i+1],borrow[i]) for i in range(n-3,0,-1)]
        return ([last]+chain+[op('CCX',cs[0],cs[1],borrow[0])]+chain[::-1])*2
    def emit(self,phase,cs,dst,sp):
        n=len(cs)
        if n<=(3 if phase else 2):
            return [op((['NEG','Z','CZ','CCZ'] if phase else ['X','CX','CCX'])[n],*cs,*(() if phase else (dst,)))]
        j=plan(phase,n,len(sp))[1]
        if j<0:return self.dirty(cs,dst,phase)
        z=sp[0];left=self.emit(False,cs[:j],z,sp[1:]);right=self.emit(phase,[z]+cs[j:],dst,sp[1:])
        return left+right+self.drop(cs[:j],z,sp)
    def drop(self,cs,z,sp):
        m=self.new();return [f'HMR q{z} b{m}',f'PUSH_CONDITION if b{m}']+self.emit(True,cs,None,sp)+['POP_CONDITION']
    def match(self,cs,key,dst,sp,drop=False):
        flip=[op('X',q) for j,q in enumerate(cs) if not(key>>j&1)]
        return flip+(self.drop(cs,dst,[dst]+sp) if drop else self.emit(False,cs,dst,sp))+flip
def optimized(J,w,v,target,sp):
    M=Gadgets();rows=J['carry_patch'];keys=[r[0] for r in rows]
    # The first bit is constant on all keys. The remaining order groups sparse patches by high word.
    order=[17,16,15,14,13,12,11,10,9,8,7,6,5,4,3,2,1,0]
    def block(rows,depth,parent,space):
        if depth==18:
            assert len(rows)==1
            word,active,want=rows[0];z,*rest=space;p=predicate(active,want,v,z,rest)
            return p+[op('CCX',parent,z,target)]+p[::-1]
        # Choose consecutive middle prefix length using approximate cost of its child leaves.
        left=18-depth;S=len(space); choices=[]
        if len(rows)>1 and S>=4:
            choices=range(1,left)
        def groups(k):
            out=defaultdict(list)
            for r in rows:out[sum((r[0]>>j&1)<<i for i,j in enumerate(order[depth:depth+k]))].append(r)
            return out
        def price(n,w):return plan(False,n,w)[0]+0.5*plan(True,n,w+1)[0]
        kbest=left
        best=len(rows)*price(left+bool(parent is not None),S-1)
        for k in choices:
            gr=groups(k)
            cost=len(gr)*price(k+bool(parent is not None),S-1)+len(rows)*price(left-k+1,S-2)
            if cost<best:best=cost;kbest=k
        gr=groups(kbest);raw=[w[j] for j in order[depth:depth+kbest]];out=[]
        for key,sub in gr.items():
            cs=([parent] if parent is not None else [])+raw
            p=(key*2+1 if parent is not None else key);q=space[0]
            f=M.match(cs,p,q,space[1:]);out+=f;out+=block(sub,depth+kbest,q,space[1:]);out+=M.match(cs,p,q,space[1:],True)
        return out
    return block(rows,0,None,sp)
def build():
    J=json.loads((BASE/'model_nw.json').read_text());G.transpositions=permutations
    cap={};sent=['BIT_STORE0 b19000','BIT_STORE0 b19001']
    def replacement(*args):cap['a']=args;return sent
    G.carry_patch=replacement;F,U,L=G.build(J);ps=optimized(*cap['a'])
    def patch(lines,p):
        i=lines.index(p[0]);assert lines[i:i+len(p)]==p;return lines[:i]+ps+lines[i+len(p):]
    F=patch(F,sent);U=patch(U,sent[::-1])
    dest=HERE/'measured';dest.mkdir(exist_ok=True)
    for name,ops in [('forward',F),('inverse',U)]:
        (dest/(name+'.kmx')).write_text('\n'.join(ops)+'\n');c=G.section(ops);L[name]=dict(ops=len(c),toffoli_like=c.operation_statistics().num_toffoli_like)
    (dest/'loader_layout.json').write_text(json.dumps(L,indent=2));print(L['forward'],L['inverse'],M if False else len(ps))
if __name__=='__main__':build()
