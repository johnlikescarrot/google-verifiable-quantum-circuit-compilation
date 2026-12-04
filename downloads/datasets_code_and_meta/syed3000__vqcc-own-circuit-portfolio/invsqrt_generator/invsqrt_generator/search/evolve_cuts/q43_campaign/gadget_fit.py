"""Refit one low-significance physical phase site using nonlinear reversible predicates."""
import sys
from itertools import combinations, product
from angle_search import *

SITES={33:(9007,40),0:(8779,41),1:(8686,39),2:(8622,38)}


def form(words, pair):
    mask,inv=pair
    return bits(words,mask) ^ inv


def flipped(words, pin, choice):
    one, two, bias=choice
    switch=form(words,one)
    if two:switch &= form(words,two)
    return bits(words,1<<pin)^switch^bias


def trial_set(pins, active, w, labels, rng):
    # Each record is an XOR or a product of two affine controls; output is reversible.
    rank={}
    def add(left,right=None):
        left,right=(min(left,right),max(left,right)) if right else (left,None)
        if right and left[0]==right[0]:return
        for neg in (0,1):rank[(left,right,neg)]=None
    for a in pins:
        add((1<<a,0))
    for a,b in combinations(pins,2):
        add(((1<<a)|(1<<b),0))
        for u,v in product((0,1),repeat=2):add((1<<a,u),(1<<b,v))
    for _ in range(2600):
        strength=w*rng.exponential(1,len(w))
        mask=fit_parity(active,labels,strength,pins)
        if mask&((1<<43)-1):add((mask&((1<<43)-1),mask>>43))
    for _ in range(12000):
        sets=[]
        for ni in rng.choice((1,1,2,2,3,5),size=2):
            ps=rng.choice(pins,size=ni,replace=False)
            sets.append((sum(1<<int(q) for q in ps),int(rng.integers(2))))
        add(*sets)
    return list(rank)


def emit_site(out, result, site, pin, choice, dx, other):
    cut=SITES[site][0];lines=PARENT.read_text().splitlines();angle_to_j={}
    for j in range(1,34):
        s=-1 if j in GAUGE else 1
        angle_to_j[Fraction(J['angles_units'][j]*s,1<<61)%2]=(j-1,s)
    angle_to_j[Fraction(J['new_rotation']['angle_units'],1<<61)%2]=(33,1)
    dmap=dict(zip(other,dx[:-1]));seen=[]
    for i in range(8518,9371):
        f=lines[i].split()
        if f[0]!='Z_POW':continue
        a=Fraction(f[2]);key=angle_to_j.get(a%2)
        if key is None:continue
        j,sign=key;seen.append(j)
        if j==site:
            assert i==cut and f[1]==f'q{pin}'
            f[2]=angle_text(Fraction(int(dx[-1]),1<<61)%2)
        elif j in dmap:f[2]=angle_text((a+Fraction(int(dmap[j])*sign,1<<61))%2)
        else:f[2]='0'
        lines[i]=' '.join(f)
    assert len(set(seen))==34
    left,right,bias=choice
    if not right:
        p=[f'CX q{i} q{pin}'for i in range(43)if left[0]>>i&1]
        if left[1]^bias:p.append(f'X q{pin}')
        frame=p
    else:
        # Compute each parity on a dirty pivot. Row-reduction adjusts the second
        # parity so this circuit works even when the affine factors overlap.
        a,b=left[0],right[0]
        u=(a&-a).bit_length()-1
        if b>>u&1:b^=a;b^=1<<u
        v=(b&~(1<<u))&-(b&~(1<<u));v=v.bit_length()-1
        assert u!=v and v>=0 and pin not in (u,v)
        prep=[f'CX q{i} q{u}' for i in range(43) if i!=u and a>>i&1]
        prep += [f'CX q{i} q{v}' for i in range(43) if i!=v and b>>i&1]
        if left[1]:prep.append(f'X q{u}')
        if right[1]:prep.append(f'X q{v}')
        frame=prep+[f'CCX q{u} q{v} q{pin}']+list(reversed(prep))
        if bias:frame.append(f'X q{pin}')
    lines[cut:cut+1]=frame+[lines[cut]]+list(reversed(frame))
    out.mkdir(exist_ok=True);text='\n'.join(lines)+'\n';(out/'invsqrt.kmx').write_text(text)
    km.Circuit(text).to_file(str(out/'invsqrt.kmb'),format='kmb')
    result.update(parent='7a4e3d7b',site=site,choice=choice,deltas=list(map(int,dx)),added_toffolis=2*bool(right),
                  sha256=hashlib.sha256((out/'invsqrt.kmb').read_bytes()).hexdigest())
    (out/'build.json').write_text(json.dumps(result,indent=2)+'\n')


def search(site,seed,drop=False):
    F,e,t=read_features();cut,pin=SITES[site];port=np.load(HERE/f'port{cut}.npy',mmap_mode='r');rng=np.random.default_rng(seed)
    physical=bits(port,1<<pin);sgn=-1 if (site+1 in GAUGE and site<33) else 1
    if not np.array_equal(physical*sgn,F[:,site]):raise ValueError('physical port differs')
    a=(J['new_rotation']['angle_units'] if site==33 else J['angles_units'][site+1])/S*sgn
    if abs(a)>16:a=(a+(1<<36))%(1<<37)-(1<<36)
    other=[j for j in range(34)if j!=site and not(drop and j==33)]
    fixed_e=e-BASE_WEIGHT*F[:,33] if drop else e
    ec=fixed_e-physical*a
    gp=t-np.abs(e);sample=np.unique(np.r_[worst_indices(gp,400),worst_indices(t-np.abs(fixed_e),300),worst_indices(t-np.abs(ec),250),worst_indices(t-np.abs(ec+a),250)])
    B=F[sample][:,other];center=ec[sample];tol=t[sample];old=physical[sample];words=port[sample]
    _,m,dual=solve(np.c_[B,old],center,tol);q=abs(dual)>1e-8
    label_flips=(np.sign(dual[q])*np.sign(a)*(1-2*old[q])>0)
    pins=[j for j in range(43)if j!=pin and np.ptp(words>>j & 1)]
    menu=trial_set(pins,words[q],abs(dual[q]),label_flips,rng);count=len(menu)
    mask=np.vstack([flipped(words,pin,opt) for opt in menu]);base_active=28_660_648/U
    # The LP dual at any fixed amplitude gives a global affine upper bound in
    # both the angle of the changed site and its binary truth column.
    lb=np.full(count,min(.2*a,1.8*a)-.25);ub=np.full(count,max(.2*a,1.8*a)+.25)
    n_rot=33 if drop else 34
    def charge(n,margin64):return n*(.14*np.log2(n*2.**64/(np.pi*margin64))+1.325)
    base_charge=charge(34,base_active*U)
    fees=np.array([2*bool(z[1]) for z in menu]);floors=n_rot*2.**64/(np.pi*U)*np.exp2(-((base_charge-fees)/n_rot-1.325)/.14)
    envelopes=[]
    def tighten(col,am):
        _,top,du=solve(B,center+col*am,tol);nz=np.flatnonzero(abs(du)>1e-9)
        slope=mask[:,nz]@du[nz];intercept=top-am*(col[nz]@du[nz]);delta=floors-intercept-1e-7
        p=slope>1e-9;n=slope< -1e-9
        lb[p]=np.maximum(lb[p],delta[p]/slope[p]);ub[n]=np.minimum(ub[n],delta[n]/slope[n]);lb[(~(p|n))&(delta>0)]=np.inf
        envelopes.append((intercept,slope))
    for f in (.45,.75,1.,1.25,1.55):tighten(old,f*a)
    for f in (0.,.9*a):tighten(1-old,f)
    print('site',site,'base angle',a,'baseline sample',m*U,'menu',count,'after first bounds',int(np.sum(lb<=ub)),flush=True)
    best_gain=0.;measured=[];full_pool=np.unique(np.r_[sample,worst_indices(gp,1600)])
    # Use the same full-domain validation for every shortlist entry.
    for round_no in range(320):
        good=np.flatnonzero(lb<=ub)
        if not len(good):break
        mid=(lb[good]+ub[good])/2
        price=np.min([h+mid*v[good] for h,v in envelopes[-18:]],axis=0)-floors[good]
        i=int(good[np.argmax(price)]) if round_no%5!=4 else int(rng.choice(good))
        col=mask[i];fit,upper,_=solve(np.c_[B,col],center,tol)
        amplitude=np.clip(fit[-1],lb[i],ub[i]);tighten(col,amplitude);tighten(col,.5*(amplitude+a));lb[i]=np.inf
        if upper>=floors[i]-1e-7:
            yy=flipped(port,pin,menu[i]);use=full_pool.copy()
            for step in range(22):
                raw,hi,_=solve(np.c_[F[use][:,other],yy[use]],ec[use],t[use]);ds=np.rint(raw*S).astype(np.int64);real=ds/S
                if hi<floors[i]-1e-6:break
                total=fixed_e.copy();total-=a*physical
                coeff=np.zeros(34);coeff[other]=real[:-1];total+=dot_all(F,coeff)+real[-1]*yy
                gap=t-abs(total);lo=float(gap.min());idx=int(gap.argmin());
                if hi-lo>2e-6:
                    use=np.union1d(use,worst_indices(gap,80));continue
                gain=43*(base_charge-charge(n_rot,lo*U)-2*bool(menu[i][1]));measured.append([site,menu[i],lo*U,gain])
                if gain>best_gain+.03:
                    best_gain=gain;out=HERE/f'gadget{site}r{n_rot}_{lo*U:.0f}_{seed}';emit_site(out,dict(min_margin64=lo*U,model_gain=gain,x_min=idx+1,input_count=N,n_rot=n_rot),site,pin,menu[i],ds,other)
                    print('candidate',out.name,'estimated score gain',gain,flush=True)
                break
        if round_no%40==0:print('round',round_no,'surviving',len(good),'best',best_gain,flush=True)
    (HERE/f'gadget{site}r{n_rot}_{seed}.json').write_text(json.dumps(dict(menu=count,results=measured,surviving=int(np.sum(lb<=ub))),indent=1)+'\n')
    print('complete',site,best_gain,'survivors',int(np.sum(lb<=ub)),flush=True)


if __name__=='__main__':search(int(sys.argv[1]),int(sys.argv[2]) if len(sys.argv)>2 else 51837,'--drop' in sys.argv[3:])
