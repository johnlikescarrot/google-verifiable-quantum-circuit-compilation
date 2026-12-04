"""Check if original 64-row A/S refitting pays for replacing costly signed product rounding carries."""
from tablefit import *
from repair import policy

def altered_prod(d,se,h,i,rule):
    word=(se&31)|((h&1023)<<5);word^=1<<14;par=d>>8&1
    for j in range(10):
        q=word>>(5+j)&1;shift=8-j
        if shift>0:
            src=d>>(shift+1);u=d>>shift&1;l=d>>(shift-1)&1;cc=((l^u)*(q^par^1))^u
            if j==i:cc=[cc,u,u^q^par^1,l,l^q^par^1,1-q,q,np.ones_like(q),np.zeros_like(q)][rule]
        elif shift==0:src=d>>1;cc=(d&1)*(q^par)
        else:src=d;cc=0
        mask=(1<<(5+j))-1;word=(word&~mask)|((word+(1-2*q)*(src+cc))&mask)
    return word^(1<<14)
def screen():
    crit=np.load(HERE/'critical.npz')
    rng=np.random.default_rng(25891)
    x=np.unique(np.r_[crit['xp'],crit['xm'],rng.integers(1,LIM+1,12000),np.arange(1,400)])
    v,h,k,d,se,m=inputs(x)
    r=[isqrt((1<<130)//int(z))for z in x];tar=np.fromiter((((z+1)>>1)&((1<<64)-1)for z in r),np.uint64,len(r));tol=np.fromiter((z>>25 for z in r),np.int64,len(r))
    margin={}
    for e in range(-8,9):
        ph=phase(phase_word(v,2*(m+e),k),k)<<np.uint64(2);margin[e]=tol-np.abs((ph-tar).view(np.int64))
    answer=[]
    V=np.arange(4096);options=[]
    for g,(a0,s0) in enumerate(zip(A,B)):
        vv=V[g*64:g*64+64];rec=[]
        for a,s in itertools.product(range(max(0,a0-7),min(8191,a0+7)+1),range(max(0,s0-9),min(127,s0+9)+1)):
            fold=coef(a,s,vv)-D[vv]
            if np.max(abs(fold))<=4:rec.append((a,s,fold+4))
        options.append(rec)
    for i in range(8):
      for rule in range(1,9):
        z=np.full((4096,9),1<<62,np.int64)
        for j,step in enumerate(STEPS):
            dd=d+step;ss=seedfull(v,dd)//2;w=altered_prod(dd,ss,h,i,rule);mm=((w+8192)&16383)-8192
            delta=mm-m;bad=((w>>14^w>>13)&1)!=1
            bad|=abs(delta)>8
            np.minimum.at(z[:,j],v[bad],-1<<62)
            for e in np.unique(delta[~bad]):
                use=(delta==e)&~bad;np.minimum.at(z[:,j],v[use],margin[int(e)][use])
        choices=[]
        for g,rows in enumerate(options):
            vv=np.arange(g*64,g*64+64);best=None
            for a,s,ix in rows:
                mm=z[vv,ix];bad=sum(mm<0)
                c=(int(bad),-int(np.min(mm)),abs(a-A[g])+abs(s-B[g]),int(a),int(s))
                if best is None or c<best:best=c
            choices.append(best)
        wrong=int(sum(t[0]for t in choices));nbin=int(sum(t[0]>0 for t in choices))
        answer.append(dict(i=i,rule=rule,failed_roots=wrong,failed_bins=nbin,oracle_roots_failed=int((z.max(1)<0).sum()),rows=choices))
      print('scanned',i,'best',min((r['failed_roots'],r['i'],r['rule'])for r in answer),flush=True)
    (HERE/'joint_round_results.json').write_text(json.dumps(answer,indent=1,default=int))
if __name__=='__main__':screen()
