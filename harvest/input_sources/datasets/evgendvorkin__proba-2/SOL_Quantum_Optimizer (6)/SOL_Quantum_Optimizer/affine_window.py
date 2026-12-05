"""Exact CCX/CSWAP pair compression through affine networks (X, CX, SWAP).
Conjugate the second CCX through the intervening affine circuit. Merge the
nonlinear fanout for a common product (up to affine correction), or resynthesize
a same-target rank-two quadratic form. Identical single-bit guards are allowed;
the active branch is checked exactly, the inactive affine network is unchanged.
All checks use Boolean ANF on arbitrary inputs. Measurement, phase, classical
writes, and condition-stack boundaries are barriers.
"""
import argparse,json,re,itertools,random
from pathlib import Path

def parse(l):
    p=l.split(); n={'X':1,'CX':2,'SWAP':2,'CCX':3}.get(p[0]) if p else None
    if n is None or len(p)!=n+1 or not all(re.fullmatch(r'q\d+',x) for x in p[1:]):return None
    q=tuple(int(x[1:]) for x in p[1:]);return (p[0],q) if len(set(q))==len(q) else None

def mul(p,q):
    r=set()
    for a in p:
        for b in q:
            c=a|b
            if c in r:r.remove(c)
            else:r.add(c)
    return r

def affine_state(gates,n):
    q=[{1<<i} for i in range(n)]
    for g,a in gates:
        if g=='X':q[a[0]]^={0}
        elif g=='CX':q[a[1]]^=q[a[0]]
        elif g=='SWAP':q[a[0]],q[a[1]]=q[a[1]],q[a[0]]
        elif g=='CCX':q[a[2]]^=mul(q[a[0]],q[a[1]])
    return q

def emit(g,a):return g+' '+' '.join('q'+str(i) for i in a)

def same_target_polynomial(P,t,n):
    # The quadratic part of a single product has alternating rank at most two.
    if any(v.bit_count()>2 or (v>>t&1) for v in P):return None
    Q={v for v in P if v.bit_count()==2};out=[]
    if Q:
        edge=min(Q);a=(edge&-edge).bit_length()-1;b=(edge^(1<<a)).bit_length()-1
        A={i for i in range(n) if ((1<<i)|(1<<b)) in Q and i!=b}
        B={i for i in range(n) if ((1<<i)|(1<<a)) in Q and i!=a}
        prod=mul({1<<i for i in A},{1<<i for i in B})
        if {v for v in prod if v.bit_count()==2}!=Q:return None
        # a in A but not B, b in B but not A; no target dependence.
        pre=[('CX',(i,a)) for i in sorted(A-{a})]+[('CX',(i,b)) for i in sorted(B-{b})]
        out=pre+[('CCX',(a,b,t))]+list(reversed(pre));P=P^prod
    if any(v.bit_count()>1 for v in P):return None
    out += [('CX',(v.bit_length()-1,t)) for v in sorted(P) if v]
    if 0 in P:out.append(('X',(t,)))
    return out

def pair(first,middle,last,n):
    a,b,t=first[1];c,d,u=last[1];p={ (1<<a)|(1<<b) }
    q=affine_state([first]+middle,n);product=mul(q[c],q[d]);delta=product^p
    # Pull the second target direction back through the affine network.
    v2=1<<u
    for g,ar in reversed(middle):
        if g=='CX' and v2>>ar[0]&1:v2^=1<<ar[1]
        if g=='SWAP' and ((v2>>ar[0])^(v2>>ar[1]))&1:v2^=(1<<ar[0])|(1<<ar[1])
    if v2==1<<t:
        r=same_target_polynomial(delta,t,n)
        if r is not None and affine_state(r+middle,n)==affine_state([first]+middle+[last],n):return r+middle
    # The second product differs from the first by an affine form only.
    if any(v.bit_count()>1 for v in delta):return None
    v=v2^(1<<t)
    if v&((1<<a)|(1<<b)):return None
    # Affine correction must not be changed by nonlinear fanout or its own update.
    mask=sum(k for k in delta if k)
    if (mask&v).bit_count()%2 or (mask&v2).bit_count()%2:return None
    out=[]
    if v:
        k=(v&-v).bit_length()-1;others=[i for i in range(n) if v>>i&1 and i!=k]
        fan=[('CX',(k,i)) for i in others]
        out+=fan+[('CCX',(a,b,k))]+list(reversed(fan))
    if delta:
        k=(v2&-v2).bit_length()-1;others=[i for i in range(n) if v2>>i&1 and i!=k]
        fan=[('CX',(k,i)) for i in others]
        # In this coordinate frame the parity has no k dependence.
        corr=mask
        if (corr&sum(1<<i for i in others)).bit_count()%2:corr^=1<<k
        if corr>>k&1:return None
        out+=fan+[('CX',(i,k)) for i in range(n) if corr>>i&1]+([('X',(k,))] if 0 in delta else [])+list(reversed(fan))
    out+=middle
    # Independent exact symbolic equivalence, including linear and constant terms.
    if affine_state(out,n)!=affine_state([first]+middle+[last],n):return None
    return out

def extended_parse(l):
    p=l.split(' if ')
    if len(p)>2 or (len(p)==2 and not re.fullmatch(r'b\d+',p[1])):return None
    g=parse(p[0]);a=p[0].split()
    if g is None and len(a)==4 and a[0]=='CSWAP' and all(re.fullmatch(r'q\d+',v) for v in a[1:]):
        q=tuple(int(x[1:]) for x in a[1:]);g=('CSWAP',q) if len(set(q))==3 else None
    return (g,p[1] if len(p)==2 else '') if g else None

def split_nonlinear(g):
    if g[0]=='CCX':return [],g,[]
    a,b,c=g[1];cx=('CX',(b,c));return [cx],('CCX',(a,c,b)),[cx]

def optimize_extended(lines,window=2048):
    lines=list(lines);moves=[];i=0;sites=0
    n=max((int(x) for l in lines for x in re.findall(r'\bq(\d+)\b',l)),default=0)+1
    while i<len(lines):
        a=extended_parse(lines[i]);found=False
        if a and a[0][0] in ('CCX','CSWAP'):
            first,guard=a;pre,f,post=split_nonlinear(first);mid=[];src_mid=[]
            for j in range(i+1,min(len(lines),i+window+1)):
                b=extended_parse(lines[j])
                if not b:break
                g,gg=b
                if g[0] in ('CCX','CSWAP'):
                    if gg!=guard:break
                    before,l,after=split_nonlinear(g);sites+=1
                    r=pair(f,post+mid+before,l,n)
                    if r is not None:
                        # Output r ends with the original middle network (including
                        # virtual CSWAP conjugations). Keep its actual guards.
                        k=len(post)+len(mid)+len(before);prefix=r[:-k] if k else r
                        suffix=' if '+guard if guard else ''
                        new=[emit(op,ar)+suffix for op,ar in pre+prefix+post]+src_mid+[emit(op,ar)+suffix for op,ar in before+after]
                        old=lines[i:j+1]
                        # exact active branch already certified; recheck entire active window.
                        def active(l):
                            g=extended_parse(l)[0];p,q,s=split_nonlinear(g) if g[0] in ('CCX','CSWAP') else ([],g,[]);return p+[q]+s
                        assert affine_state([g for l in old for g in active(l)],n)==affine_state([g for l in new for g in active(l)],n)
                        saved=2-sum(extended_parse(l)[0][0] in ('CCX','CSWAP') for l in new)
                        assert saved>0
                        moves.append({'index':i,'partner':j,'before':old,'after':new,'saved':saved});lines[i:j+1]=new;found=True
                    break
                if gg not in ('',guard) or (not guard and gg):break
                mid.append(g);src_mid.append(lines[j])
        if not found:i+=1
    return lines,moves,sites

def optimize(lines,window=2048):
    lines=list(lines);moves=[];i=0;sites=0
    n=max((int(x) for l in lines for x in re.findall(r'\bq(\d+)\b',l)),default=0)+1
    while i<len(lines):
        f=parse(lines[i]);found=False
        if f and f[0]=='CCX':
            mid=[]
            for j in range(i+1,min(len(lines),i+window+1)):
                g=parse(lines[j]);
                if not g:break
                if g[0]=='CCX':
                    sites+=1;r=pair(f,mid,g,n)
                    if r is not None:
                        old=lines[i:j+1];new=[emit(op,ar) for op,ar in r];moves.append({'index':i,'partner':j,'before':old,'after':new,'saved':2-sum(op=='CCX' for op,ar in r)});lines[i:j+1]=new;found=True
                    break
                mid.append(g)
        if not found:i+=1
    return lines,moves,sites

def evaluate(gates,x):
    for op,a in gates:
        if op=='X':x^=1<<a[0]
        elif op=='CX':x^=((x>>a[0])&1)<<a[1]
        elif op=='SWAP':
            if ((x>>a[0])^(x>>a[1]))&1:x^=(1<<a[0])|(1<<a[1])
        elif op=='CCX':x^=((x>>a[0])&(x>>a[1])&1)<<a[2]
    return x

def selftest():
    rng=random.Random(93);n=6;count=0;hits=0
    cases=[['CCX q0 q1 q2','CX q0 q1','X q1','CCX q0 q1 q3'],['CCX q0 q1 q2','SWAP q0 q4','CCX q4 q1 q3'],['CCX q0 q1 q2','X q1','CCX q0 q1 q3'],['CCX q0 q1 q2','CX q2 q3','CCX q0 q1 q3']]
    for l in cases:
        out,m,_=optimize(l);assert m,l
        for x in range(1<<n):assert evaluate([parse(s) for s in l],x)==evaluate([parse(s) for s in out],x)
        count+=64;hits+=len(m)
    for _ in range(1500):
        f=('CCX',tuple(rng.sample(range(n),3)));l=('CCX',tuple(rng.sample(range(n),3)));mid=[]
        for _ in range(rng.randrange(9)):
            op=rng.choice(['X','CX','SWAP']);mid.append((op,tuple(rng.sample(range(n),1 if op=='X' else 2))))
        r=pair(f,mid,l,n)
        if r is not None:
            hits+=1
            for x in range(1<<n):assert evaluate([f]+mid+[l],x)==evaluate(r,x)
            count+=64
    for barrier in ['HMR q4 b1','Z q4','CX q4 q3 if b0','PUSH_CONDITION if b0']:
        assert not optimize(['CCX q0 q1 q2',barrier,'CCX q0 q1 q3'])[1]
    # Same-target products with different affine control bases and CSWAP virtual expansion.
    ex_cases=[['CCX q0 q1 q2','CX q3 q1','CCX q0 q1 q2'],['CSWAP q0 q1 q2','CSWAP q0 q1 q2'],['CCX q0 q1 q2 if b0','SWAP q0 q4','CCX q4 q1 q3 if b0']]
    for l in ex_cases:
        out,m,_=optimize_extended(l);assert m,l
        for active in (False,True):
            def eval_guard(ls,x):
                for line in ls:
                    g,guard=extended_parse(line)
                    if guard and not active:continue
                    pre,core,post=split_nonlinear(g) if g[0] in ('CSWAP','CCX') else ([],g,[]);x=evaluate(pre+[core]+post,x)
                return x
            for x in range(1<<n):assert eval_guard(l,x)==eval_guard(out,x)
            count+=64
        hits+=len(m)
    return {'random_windows':1500,'accepted_test_windows':hits,'exhaustive_assignments':count,'barriers':4}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('input',nargs='?');p.add_argument('output',nargs='?');a=p.parse_args();print(json.dumps(selftest()))
    if a.input:
        if not a.output:p.error('output required')
        out,m,s=optimize_extended(Path(a.input).read_text().splitlines());Path(a.output).write_text('\n'.join(out)+'\n');print(json.dumps({'windows':s,'rewrites':m}))
