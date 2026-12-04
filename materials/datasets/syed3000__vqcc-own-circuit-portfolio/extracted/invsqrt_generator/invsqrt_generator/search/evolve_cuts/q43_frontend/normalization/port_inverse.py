"""Relabel a verified inverse-route delta onto a physically equivalent Q42 interval."""
from inverse_route import *
import re
def patch(parent,tag,source="crt_both_early"):
    target=parent.read_text().splitlines();old=(H/'crt_early_phase/invsqrt.kmx').read_text().splitlines()
    new=(H/source/'invsqrt.kmx').read_text().splitlines()
    end='HMR q23 b1193';oe=old.index(end);os=old.index('CSWAP q19 q4 q10');te=target.index(end);ts=[j for j,s in enumerate(target[:te])if s.startswith('CSWAP')][-34];ne=new.index(end)
    src,targetblk=old[os:oe],target[ts:te];origmap={};assert len(src)==len(targetblk)
    for a,b in zip(src,targetblk):
        an=a.split();bn=b.split();assert an[0]==bn[0] and len(an)==len(bn)
        for u,v in zip(an[1:],bn[1:]):
            i,j=int(u[1:]),int(v[1:]);assert i not in origmap or origmap[i]==j;origmap[i]=j
    assert len(origmap)==len(set(origmap.values()))
    xs=sample().astype(np.uint64);k=(21-(np.searchsorted(1<<np.arange(23),xs,side='right')-1))//2;n=xs<<(2*k.astype(np.uint64))
    ws=[km.q(i)for i in range(42)];init=((xs[None,:]>>np.arange(42,dtype=np.uint64)[:,None])&1).astype(bool)
    s=km.Simulator(len(xs),seed=81133);s.write_across_shots(ws,init);s.do(km.Circuit('\n'.join(target[:ts])));data=s.read_across_shots(ws)
    for lane in range(2):
        for bit,w in enumerate(XDATA[lane]):assert np.array_equal(data[origmap[w]],(n>>(2*bit+lane))&1)
    for w,c in [(0,0x7c0),(17,0x780),(18,0x7e0),(19,0x7f8),(22,0x1fe),(23,0x3fc),(24,0x7f0),(25,0x700)]:
        assert np.array_equal(data[origmap[w]],(np.uint64(c)>>k.astype(np.uint64))&1)
    unused=[j for j in range(42)if j not in origmap.values() and not np.any(data[j])]
    for i,j in zip([7,9,13,16],unused):origmap[i]=j
    repl=lambda m:'q'+str(origmap[int(m[1])]);delta=[re.sub(r'q(\d+)',repl,x)for x in new[os:ne]]
    target[ts:te]=delta;dest=H/tag;dest.mkdir(exist_ok=True);kmx='\n'.join(target)+'\n';(dest/'invsqrt.kmx').write_text(kmx);km.Circuit(kmx).to_file(str(dest/'invsqrt.kmb'),format='kmb')
    (dest/'build.json').write_text(json.dumps(dict(sha=hashlib.sha256((dest/'invsqrt.kmb').read_bytes()).hexdigest(),source=hashlib.sha256(parent.with_suffix('.kmb').read_bytes()).hexdigest(),mapped=origmap,first=ts+1,end=te),indent=1));print(dest,flush=True)
if __name__=='__main__':patch(H/'crt_q42_fourboth/invsqrt.kmx','crt_both_q42_fourboth')
