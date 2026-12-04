"""Inverse-first coefficient transport while preserving four extra numerator owners."""
from build import *
from transport import columns,ADDR,FULL,search,form,product,parity,linear,source_loader
from itertools import combinations
import random

def price(z):return counted(z)[0]

def conditional(cc,bit):
    return [f'PUSH_CONDITION if b{bit}']+cc+['POP_CONDITION']

def ccadder(a,w,cin,minus=False):
    if len(a)!=len(w)-1:raise ValueError(('signed row width',len(a),len(w)))
    f=[];u=[];ci=cin
    for ai,bi in zip(a,w):
        f+=gates('CX',[(ai,bi),(ai,ci)])+gates('CCX',[(ci,bi,ai)])
        u.append(gates('CCX',[(ci,bi,ai)])+gates('CX',[(ai,ci),(ci,bi)]))
        ci=ai
    out=f+gates('CX',[(ci,w[-1])])+[s for part in u[::-1]for s in part]
    return out[::-1] if minus else out

def borrowed_add(a,w,work,cap,sub):
    # Pad a short adder with other restored circuit wires; cancel the borrowed high value afterwards.
    def equal(x,y,space,minus):
        b=km.CircuitBuilder();xx=b.alloc_qubits(len(x));yy=b.alloc_qubits(len(y));b.set_max_qubits(len(x)+len(y)+len(space));(b.isub if minus else b.iadd)(xx,target=yy);s=generated_text(b.finish_circuit());wires=x+y+space
        return re.sub(r'\bq(\d+)\b',lambda m:'q'+str(wires[int(m[1])]),s).splitlines()
    need=len(w)-len(a)
    dd=list(work)+[x for x in range(cap)if x not in set(w+a+work)];pad=dd[:need];sp=[x for x in work if x not in pad]
    out=equal(a+pad,w,sp,sub)
    if any(x not in work for x in pad):out+=equal(pad,w[len(a):],sp,not sub)
    return out

def precondition(bits,adr,bank,ops,seed):
    rng=random.Random(seed);bits=list(bits);opsout=[]
    for _ in range(ops):
        j=rng.randrange(len(bits));others=[i for i in range(len(bits))if i!=j];gen=[FULL]+ADDR+[bits[k]for k in others]
        wires=adr+[bank[k]for k in others];f=rng.randrange(1,1<<len(wires))<<1;g=rng.randrange(1,1<<len(wires))<<1
        opsout+=product(f,g,wires,bank[j]);bits[j]^=parity(gen,f)&parity(gen,g)
    return bits,opsout
def bridge(a,t,old,new,free=[]):
    # Precondition each end of the same care-domain bijection; an orientation can change quadratic reachability.
    for amount in (0,1,2,3,4,5,6,8):
      for seed in range(12):
        source,pre=precondition(old,a,t,amount,46511+seed);dest,last=precondition(new,a,t,amount,73211+seed)
        todo=list(range(len(t)));rng=random.Random(seed);rng.shuffle(todo);mid=[];ok=True
        while todo:
            found=None
            for j in todo:
                use=[i for i in range(len(t))if i!=j];val=source[j]^dest[j];gen=[FULL]+ADDR+[source[k]for k in use];w=a+[t[k]for k in use]
                if linear(gen+[x&y for x,y in combinations(gen,2)],val)is not None:found=j,use,val,gen,w;break
            if found is None:ok=False;break
            j,use,val,gen,w=found;af,p=search(gen,val,0x3c891+j)
            mid+=form(af,w,t[j])
            for f,g in p:mid+=product(f,g,w,t[j])
            source[j]=dest[j];todo.remove(j)
        if ok:return pre+mid+last[::-1]
    raise ValueError('bridge failed')
def initialize(table,a,qs,sp):
    opts=[]
    try:opts.append(rom(table,a,qs,sp))
    except ValueError:pass
    try:opts.append(source_loader(a,qs,columns(table,len(qs)),sp))
    except (IndexError,ValueError,AssertionError):pass
    if not opts and len(sp)>=2 and len(qs)>=2:
        base=list(map(int,table));sub=initialize([x&((1<<(len(qs)-1))-1)for x in base],a,qs[:-1],sp+[qs[-1]])
        src=[FULL]+ADDR+columns(base,len(qs)-1);w=a+qs[:-1];goal=columns(base,len(qs))[-1]
        try:
            aa,pr=search(src,goal,72329);tail=form(aa,w,qs[-1])
            for f,g in pr:tail+=product(f,g,w,qs[-1])
        except ValueError:
            # Last output can use the other five as restored dirty workspace for a unary traversal.
            from narrow_qrom import Tape
            tp=Tape();c,u=sp[:2];t=qs[-1];borrow=qs[0]
            for high in range(8):
                vals=[(x>>(len(qs)-1))&1 for x in base[8*high:8*high+8]]
                if not any(vals):continue
                wires=a[3:];neg=[w for i,w in enumerate(wires)if not (high>>i)&1]
                for w0 in neg:tp.g('X',w0)
                tp.g('CCX',a[3],a[4],u);tp.g('CCX',u,a[5],c);tp.erase(a[3],a[4],u)
                for w0 in neg:tp.g('X',w0)
                for i in range(3):
                    for mask in range(8):
                        if mask>>i&1:vals[mask]^=vals[mask^(1<<i)]
                for mask,bit in enumerate(vals):
                    if not bit:continue
                    f=[a[i]for i in range(3)if mask>>i&1]
                    if not f:tp.g('CX',c,t)
                    elif len(f)==1:tp.g('CCX',c,f[0],t)
                    else:
                        tp.g('CCX',f[0],f[1],u)
                        if len(f)==2:tp.g('CCX',c,u,t)
                        else:
                            for turn in range(2):tp.g('CCX',c,f[2],borrow);tp.g('CCX',borrow,u,t)
                        tp.erase(f[0],f[1],u)
                for w0 in neg:tp.g('X',w0)
                tp.g('CCX',a[3],a[4],u);tp.erase(u,a[5],c);tp.erase(a[3],a[4],u)
                for w0 in neg:tp.g('X',w0)
            tail=tp.lines
        opts.append(sub+tail)
    if not opts:raise ValueError(('no loader',len(qs),len(sp)))
    return min(opts,key=counted)
def run():
    cap=43;vbits=list(range(11,22));rr=vbits[:5];a=vbits[5:];low=list(range(26,30));ww=low+rr
    spectators=list(range(11))+list(range(22,26))+list(range(35,39))
    protected=set(spectators+a);pool=set(range(cap));signwire=34;bank=list(range(30,35))+list(range(39,42));carry=42
    C=ww+list(range(30,35));z=np.load(CAMPAIGN/'root11_64_chart.npz');T=z['table'];s=T[:,1];spec=(T[:,2]!=0).astype(int);A=T[:,0]+1-spec-256
    C_low=list(map(int,A&255));den=list(map(int,s));decode=[];encode=[];led=[]
    def add(name,body,inv):
        decode.extend(body);encode.insert(0,inv);led.append([name,price(body),price(inv)])
    free=lambda ws:sorted(pool-protected-set(ws))
    # High coefficient reveals no additional residual information; repayment is deferred to the matching middle encoder.
    pay=[f'Z q{w} if b{5000+j}'for j,w in enumerate(C[9:])]
    decode += [f'HMR q{w} b{5000+j}'for j,w in enumerate(C[9:])]
    # Build the low intercept and subtract it modulo 512.
    lu=initialize(C_low,a,bank,free(ww+bank))
    decode+=lu;led.append(['load low eight intercept',price(lu),0])
    x0,x1=borrowed_add(bank,ww,[carry],cap,True),None
    # X bit8 from A8 is an XOR into the data; a rich live low table makes this a short quadratic program.
    src=[FULL]+ADDR+columns(C_low,8);w=a+bank;ta=columns(A>>8,1)[0];af,pr=search(src,ta,116393)
    adj=form(af,w,ww[8])
    for f,g in pr:adj+=product(f,g,w,ww[8])
    decode+=x0+adj;led.append(['subtract low intercept and its ninth bit',price(x0+adj),0])
    # Integrators can keep the same coefficient wire numbers even though they temporarily hold slope values.
    tr=bridge(a,bank,columns(C_low,8),columns(den,8))
    add('eight-wire intercept/slope bridge',tr,tr[::-1])
    add('unbias signed nine-bit word',gates('X',[(ww[-1],)]),gates('X',[(ww[-1],)]))
    for i in range(4,-1,-1):
        q=rr[i];ds=4-i;dst=ww[:4+i];ss=bank[ds+1:];assert len(ss)==len(dst)-1
        pf,pu=single_shift(i,bank,q,carry);frame=gates('CX',[(q,y)for y in dst])
        act=ccadder(ss,dst,carry)
        add('inverse signed residual row '+str(i),pf+frame+act[::-1]+frame+pu,pf+frame+act+frame+pu)
    # S and the four equal seed bits are measured; each associated phase is paid on the restored value.
    dseed=gates('CX',[(low[0],w)for w in low[1:]])+[f'HMR q{low[0]} b5020']
    dseed += [f'HMR q{w} b{5030+j}'for j,w in enumerate(bank)]
    decode+=dseed
    # Recreate S and the two exceptional addresses in one call; r is already available during this direction.
    tab=list(map(int,s|(spec<<8)));temp=carry
    prep=initialize(tab,a,bank+[temp],free(rr+bank+[temp]))
    init=gates('X',[(w,)for w in low])+gates('X',[(rr[0],)])+gates('CCX',[(temp,rr[0],low[0])])+gates('X',[(rr[0],)])
    for w0 in low[1:]:init+=gates('CX',[(low[0],w0)])+gates('X',[(w0,)])
    prep+=init+[f'Z q{low[0]} if b5020']+[f'Z q{w} if b{5030+j}'for j,w in enumerate(bank)]
    sp=free(ww+bank+[temp]);prep+=rom(list(map(int,spec)),a,[temp],sp,True) if sp else small_exception(a,temp,bank,ww)
    led.append(['retire seed and slope / recreate with phase repayment',price(dseed),price(prep)])
    enc=prep+[s for group in encode for s in group]
    # With the residual consumed, acquire the carry in a clean tenth bit before restoring six high intercept bits.
    enc+=borrowed_add(bank,ww+[carry],[],cap,False)
    sp=free(ww+bank+[carry]);enc+=rom(C_low,a,bank,sp,True)
    # C low[8] and carry physically form the bottom two bits of the six-bit high word.
    # Return the carried bit to its native q30 owner by a free swap, then add A8 and A9.
    enc+=gates('SWAP',[(carry,30)]);high=ww[8:9]+[30,31,32,33,34];small=[39,40]
    parts=A>>8;upn=((parts>>2)&15)|((parts&3)<<4)
    got=initialize(list(map(int,upn)),a,high[2:]+small,free(ww+high[1:]+small))
    enc+=got;enc+=borrowed_add(small,high,free(ww+high[1:]+small),cap,False)
    enc+=rom(list(map(int,parts&3)),a,small,free(ww+high[1:]+small),True)+pay
    rec=dict(cap=cap,C=C,address=a,r=rr,k=list(range(22,26)),numerator_spectators=list(range(11))+list(range(35,39)),ledger=led)
    return decode,enc,rec

def small_exception(a,q,used,w):
    # A sparse predicate of six address bits: construct its measured phase using project-local dry ancillas after earlier slots release.
    # Both exceptional bins are one of the two roots in their unique high/low conjunction.
    # Native table erasure has only a single clean target so we use two borrowed source registers with exact restoration.
    return exception_hmr(a,q,used,w)
def exception_hmr(a,q,bank,ww):
    # The measured exceptional predicate is quadratic in the live 8-bit slope and 6 address bits.
    z=np.load(CAMPAIGN/'root11_64_chart.npz');tt=z['table'];sn=columns(tt[:,1],8);f=columns((tt[:,2]!=0).astype(int),1)[0]
    w=a+bank;src=[FULL]+ADDR+sn;terms=[(v,(i,))for i,v in enumerate(src)]+[(src[i]&src[j],(i,j))for i in range(1,len(src))for j in range(1,i)]
    mask=linear([x for x,t in terms],f)
    if mask is None:raise ValueError('sparse exceptional predicate needs other payload')
    out=[f'HMR q{q} b54','PUSH_CONDITION if b54']
    for j,(_,t)in enumerate(terms):
        if not mask>>j&1:continue
        bit=[w[k-1]for k in t if k];out.append('NEG' if not bit else ('Z 'if len(bit)==1 else 'CZ ')+' '.join(f'q{ww}'for ww in bit))
    return out+['POP_CONDITION']

def testit(d,e,l):
    z=np.load(CAMPAIGN/'root11_64_chart.npz');v=np.arange(2048,dtype=np.uint64);C=z['coefficients'].astype(np.uint64)
    bits=[km.q(i)for i in range(43)];rng=np.random.default_rng(29177);data=np.zeros((43,len(v)),bool)
    for w in l['k']+l['numerator_spectators']:data[w]=rng.integers(0,2,len(v)).astype(bool)
    for i,w in enumerate(l['address']):data[w]=(v>>(5+i))&1
    for i,w in enumerate(l['C']):data[w]=(C>>i)&1
    end=data.copy()
    for w in l['C']:end[w]=0
    for i,w in enumerate(l['r']):end[w]=(v>>i)&1
    sim=km.Simulator(len(v),seed=29592);sim.write_across_shots(bits,data);dc=km.Circuit('\n'.join(d));ec=km.Circuit('\n'.join(e));sim.do(dc)
    actual=sim.read_across_shots(bits)
    if not np.array_equal(actual,end):raise AssertionError(('restored r mismatch',np.where(np.any(actual!=end,axis=1)),np.where(np.any(actual!=end,axis=0))[0][:4]))
    sim.do(ec);actual=sim.read_across_shots(bits)
    if not np.array_equal(actual,data):raise AssertionError(('reloaded C mismatch',np.where(np.any(actual!=data,axis=1)),np.where(np.any(actual!=data,axis=0))[0][:4]))
    assert sim.read_phase_flipped_across_shots(out=int)==0
    return dict(checked=2048,parity_independent=True,spectator_preservation=True,sampled_phase_failures=0)
if __name__=='__main__':
    d,e,l=run();l.update(testit(d,e,l));out=HERE/'middle_q43';out.mkdir(exist_ok=True)
    for name,ops in [('decode',d),('encode',e)]:
        s='\n'.join(ops)+'\n';(out/(name+'.kmx')).write_text(s);prog=km.Circuit(s);prog.to_file(str(out/(name+'.kmb')),format='kmb')
        l[name]=dict(ops=len(prog),width=prog.num_qubits,mean_toffolis=exact_expectation(s)['mean_numeric']['toffoli_like'])
    (out/'component.json').write_text(json.dumps(l,indent=2)+'\n');print(l['decode'],l['encode'])
