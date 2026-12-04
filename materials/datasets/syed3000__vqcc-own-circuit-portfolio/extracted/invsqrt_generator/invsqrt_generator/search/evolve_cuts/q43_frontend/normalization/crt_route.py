"""Restricted shift through polynomial residues mod (X^8+1)(X²+X+1)."""
from ports import *
def matrix_rows():
    f=[]
    for i in range(11):
        ch=1<<(i%8);p=[1,2,3][i%3]
        f.append(ch|(p<<8)|((i==10)<<10))
    return [sum((f[i]>>j&1)<<i for i in range(11))for j in range(11)]
def linear(rows):
    n=len(rows);r=rows.copy();op=[]
    for j in range(n):
        p=next(i for i in range(j,n)if r[i]>>j&1)
        if p!=j:r[j],r[p]=r[p],r[j];op.append(('SWAP',j,p))
        for i in range(n):
            if i!=j and r[i]>>j&1:r[i]^=r[j];op.append(('CX',j,i))
    assert r==[1<<i for i in range(n)]
    return list(reversed(op))
def vector(u,ops):
    for kind,a,b in ops:
        if kind=='CX':u^=((u>>a)&1)<<b
        elif ((u>>a)^(u>>b))&1:u^=(1<<a)|(1<<b)
    return u
def route():
    g=[]
    for j in range(3):
        d=1<<j
        for i in range(8):
            if i&d:continue
            f=sum((((k>>j)&1)^int((i%d)<k%d))<<k for k in range(11));g.append(('CSWAP',i,i+d,f))
    mask=lambda fn:sum(int(fn(k))<<k for k in range(11))
    g.extend([('CCX',1+8,0+8,mask(lambda k:k%3==2)),('CCX',0+8,1+8,mask(lambda k:k%3!=0)),('CCX',1+8,0+8,mask(lambda k:k%3==1))])
    l=linear(matrix_rows())
    # Constant coefficient of (P mod Q) from transformed coordinates with degree-10 coordinate cleared.
    r0=sum((vector(1<<j,list(reversed(l)))&1)<<j for j in range(10))
    g.append(('ADD',r0,10,mask(lambda k:k>0)))
    return l,g
def shift(x,k):
    l,g=route();w=vector(x,l)
    for typ,a,b,f in g:
        if f>>k&1:
            if typ=='ADD':w^=((w&a).bit_count()&1)<<b
            else:w=vector(w,[('SWAP' if typ=='CSWAP'else 'CX',a,b)])
    return vector(w,list(reversed(l)))
def emit(q,ctrl,spare,kchart,back=False,override=None):
    l,g=route();l0=[]
    for op,a,b in l:l0.append(f'{op} q{q[a]} q{q[b]}')
    gs=[];lines=[]
    for idx,(op,a,b,tt) in enumerate(g):
        if override is not None:tt=override[idx]
        s=kchart.express(tt)
        if s is None:raise ValueError(hex(tt))
        pref=[f'CX q{j} q{ctrl}' for j in range(43)if s>>j&1]
        if s>>43&1:pref.append(f'X q{ctrl}')
        if op=='ADD':
            src=[j for j in range(10)if a>>j&1]
            add=[f'CX q{q[j]} q{q[src[0]]}'for j in src[1:]]
            blk=add+[f'CCX q{ctrl} q{q[src[0]]} q{q[b]}']+add[::-1]
        else:blk=[f'{op} q{ctrl} q{q[a]} q{q[b]}']
        gs.extend(pref+blk+pref[::-1])
    lines=l0+gs+l0[::-1]
    return (lines[::-1] if back else lines)
def build_forward(parent=None,tag="crt_even",layers=None):
    q=list(range(0,22,2));xs,k,n,st=snap();cards,_=phys(st[284],xs,k,n);sp=Basis();sp.insert(2047,1<<43)
    for w,t in cards:
        if t and w not in q:sp.insert(t,1<<w)
    lines=(parent.read_text().splitlines() if parent is not None else oplines.copy())
    offset=lines.index('CSWAP q26 q0 q2')-293
    assert lines[284+offset:448+offset]==oplines[284:448]
    assert [s for s in lines[:284+offset] if not s.startswith(('#','BIT_INVERT b1304'))]==[s for s in oplines[:284] if not s.startswith(('#','BIT_INVERT b1304'))]
    prog=emit(q,37,38,sp)
    rows=[j for j,s in enumerate(lines,1)if 285+offset<=j<=447+offset and s.startswith('CSWAP')]
    assert len(rows)==17
    for j in rows:lines[j-1]=''
    lines[284+offset]= '\n'.join(prog+[lines[284+offset]])
    import json,kickmix as km,hashlib
    dest=H/tag;dest.mkdir(exist_ok=True);out='\n'.join(s for s in lines if s)+'\n';p=dest/'invsqrt.kmx';p.write_text(out)
    c=km.Circuit(out);c.to_file(str(dest/'invsqrt.kmb'),format='kmb');b=(dest/'invsqrt.kmb').read_bytes()
    (dest/'build.json').write_text(json.dumps(dict(sha=hashlib.sha256(b).hexdigest(),baseline=(hashlib.sha256(parent.with_suffix('.kmb').read_bytes()).hexdigest() if parent is not None else '7a4e3d7b'),group='forward even lane',replaced=rows,new_paid=16,verification='pending'),indent=1))
    print(dest,c,flush=True) if False else print('compiled forward',len(b),rows,flush=True)
if __name__=='__main__':
    for k in range(11):
        for b in range(11-k):assert shift(1<<b,k)==1<<(b+k)
    build_forward()
