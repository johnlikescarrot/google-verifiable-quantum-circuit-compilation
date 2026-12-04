from cubesolve import *
def run():
    K,F,C,Y,ncare=get();B=Basis();B.add(F,())
    for k,v in K.items():B.add(v,k)
    keys=[k for k in B.src if k!=()];txt=[str(len(keys))]
    for z in [F,Y]+[K[j] for j in keys]:txt += [' '.join(hex((z>>(64*j))&(2**64-1))[2:] for j in range(3))]
    (HERE/'bank_chart.txt').write_text('\n'.join(txt)+'\n')
if __name__=='__main__':run()
