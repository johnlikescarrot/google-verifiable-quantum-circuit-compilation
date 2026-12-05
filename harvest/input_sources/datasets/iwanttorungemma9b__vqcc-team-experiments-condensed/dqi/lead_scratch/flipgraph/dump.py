import sys
from pathlib import Path
import kickmix as km
R=Path('/work/public_source/lean_v3_source/parent/parent/parent/parent/packet/blocks/dqi/carry-q26-892/source/playbook/kit/decoder')
sys.modules['circ']=km
for p in ('','exp','exp/decoder','exp/convert','exp/arithmetic'): sys.path.insert(0,str(R/p))
import field as ar
t=list(ar.tensor(12)); print('terms',len(t), 'field poly check', km.GF2Field(12).mul(1<<11,2))
open('/work/seed_n12_r42.txt','w').write('12 %d %d\n'%(0x1053,len(t))+''.join('%d %d %d\n'%(m,m,v) for m,v in t))
for n in (6,8,10,24):
    try:
        tt=list(ar.tensor(n)); print('tensor',n,len(tt))
        open(f'/work/seed_n{n}_r{len(tt)}.txt','w').write('%d %d %d\n'%(n,km.GF2Field(n).polynomial if hasattr(km.GF2Field(n),'polynomial') else 0,len(tt))+''.join('%d %d %d\n'%(m,m,v) for m,v in tt))
    except Exception as e: print('tensor',n,'no:',str(e)[:80])
