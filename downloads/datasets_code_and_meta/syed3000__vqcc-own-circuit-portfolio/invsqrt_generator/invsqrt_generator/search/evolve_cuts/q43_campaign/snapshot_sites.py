"""Capture the lowest-significance physical phase ports at their exact use sites."""
from phase_data import *
from numpy.lib.format import open_memmap

SITES=(8622,8686,8779,9007)


def main():
    lines=PARENT.read_text().splitlines()
    mats={c:open_memmap(HERE/f'port{c}.npy',mode='w+',dtype='u8',shape=(N,)) for c in SITES}
    chunks=[km.Circuit('\n'.join(lines[a:b])) for a,b in zip((0,)+SITES,SITES)]
    qs=[km.q(i) for i in range(43)]
    for l in range(0,N,BATCH):
        x=np.arange(l+1,min(l+BATCH,N)+1,dtype=np.uint64)
        sim=km.Simulator(len(x),seed=l+292)
        sim.write_across_shots(qs, ((x[None,:]>>np.arange(43,dtype=np.uint64)[:,None])&1).astype(bool))
        for c,ch in zip(SITES,chunks):
            sim.do(ch)
            mats[c][l:l+len(x)]=snapshot(sim,qs)
    for m in mats.values():m.flush()
    F=np.load(HERE/'features.npy',mmap_mode='r')
    for cut,pin,col in [(8622,38,2),(8686,39,1),(8779,41,0),(9007,40,33)]:
        prediction=((mats[cut]>>pin)&1).astype(np.int8)
        print(cut,pin,col,np.unique(prediction-F[:,col],return_counts=True),np.unique(prediction+F[:,col],return_counts=True),flush=True)


if __name__=='__main__':main()
