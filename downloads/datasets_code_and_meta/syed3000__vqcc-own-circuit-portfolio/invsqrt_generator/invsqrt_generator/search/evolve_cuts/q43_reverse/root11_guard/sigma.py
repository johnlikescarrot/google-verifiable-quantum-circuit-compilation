"""Measure recoverability of original seed parity from the corrected seed and live root/coefficients."""
import json,sys,itertools
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent;CAM=HERE.parents[1]/'q43_campaign';sys.path.insert(0,str(HERE.parent))
from bank import Basis
d=np.load(CAM/'root11_64_chart.npz');v=np.repeat(np.arange(2048),2);t=np.tile([0,1],2048);c=d['coefficients'][v];s=d['seed'][v];ss=s-((s&1)^t)
def pk(a):return int.from_bytes(np.packbits(np.asarray(a,dtype=np.uint8),bitorder='little'),'little')
T=pk(s&1);N=len(v);one=(1<<N)-1
V={f'v{i}':pk((v>>i)&1) for i in range(11)}
V.update({f'C{i}':pk((c>>i)&1) for i in range(14)})
V.update({f'w{i}':pk((ss>>i)&1) for i in range(6)})
for ids in [['v'],['C'],['v','C'],['C','w'],['v','w'],['C','w','v']]:
   names=[x for x in V if x[0] in ids];B=Basis();B.add(one,());P=[]
   for a in names:B.add(V[a],(a,))
   for a,b in itertools.combinations(names,2):B.add(V[a]&V[b],(a,b))
   sol=B.sol(T);print(ids,'quadratic?',None if sol is None else (len(sol),sol),flush=True)
   if sol:continue
   for a,b,c1 in itertools.combinations(names,3):B.add(V[a]&V[b]&V[c1],(a,b,c1))
   sol=B.sol(T);print('cubic?',None if sol is None else (len(sol),sol[:12]),flush=True)
