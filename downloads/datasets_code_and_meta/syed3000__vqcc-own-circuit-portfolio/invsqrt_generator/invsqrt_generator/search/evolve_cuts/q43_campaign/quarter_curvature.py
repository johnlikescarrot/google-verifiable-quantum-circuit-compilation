"""Cover difficult quarter-scale roots with one dyadic digit correction and price the choice count."""
from itertools import combinations
from quarter_weights import *


def run(floor):
    data=np.load(HERE/f'quarter_weights_{floor}.npz');m0=data['mask'];g=np.load(HERE/f'coarse_allowed_{floor}.npy',mmap_mode='r')
    weights,B,q,starts=root_data();desired=np.flatnonzero(~m0.any(axis=1));menu=[(a,b,sgn)for a,b in [(a,a)for a in range(10)]+list(combinations(range(10),2))for sgn in (-1,1)]
    pop=np.bitwise_count(np.arange(1024,dtype=np.uint16)).astype(np.int8);passing=np.zeros((len(desired),len(menu)),bool);examples={}
    for vi,v in enumerate(desired):
        wi=weights[v];odd=np.flatnonzero(wi&1);K=1<<len(odd);ids=np.arange(K,dtype=np.int64);H=q[starts[v]:starts[v+1]]
        sig=sum(((H>>k)&1)<<j for j,k in enumerate(odd));par=np.uint64(sum(1<<j for j in range(int(B[v])&1,33,2)))
        ms=g[starts[v]:starts[v+1]]
        for mi,(a,b,sgn) in enumerate(menu):
            h=((H>>a)&1)&((H>>b)&1);keys=(sig<<1)|h
            uniq,idx=np.unique(keys,return_inverse=True);group=np.full(len(uniq),np.uint64((1<<33)-1));np.bitwise_and.at(group,idx,ms)
            shifts=2*pop[ids[:,None]&(uniq[None,:]>>1)]-pop[uniq>>1]+2*sgn*(uniq[None,:]&1)
            raw=(group[None,:]<<np.maximum(0,shifts).astype('u8'))>>np.maximum(0,-shifts).astype('u8')
            opts=np.bitwise_and.reduce(raw,axis=1)&par
            if np.any(opts):
                passing[vi,mi]=True
                if int(v) not in examples:
                    use=int(np.flatnonzero(opts)[0]);bi=(int(opts[use])&-int(opts[use])).bit_length()-1-16
                    examples[int(v)]=dict(a=a,b=b,sign=sgn,odd=list(map(int,odd)),mask=use,intercept_delta=bi)
    left=passing.any(axis=1);remain=~left;cover=[]
    while np.any(left):
        j=int(np.argmax(passing[left].sum(axis=0)));new=left&passing[:,j];cover.append([menu[j],int(new.sum())]);left &= ~new
    rec=dict(floor=floor,unserved_before=len(desired),unserved_after=int(remain.sum()),unserved=desired[remain].tolist(),greedy_cover=cover,examples=examples)
    (HERE/f'quarter_curvature_{floor}.json').write_text(json.dumps(rec,indent=1)+'\n')
    print('floor',floor,'without one correction',len(desired),'remaining',int(remain.sum()),'correction cover',cover,flush=True)


if __name__=='__main__':run(int(sys.argv[1]) if len(sys.argv)>1 else 0)
