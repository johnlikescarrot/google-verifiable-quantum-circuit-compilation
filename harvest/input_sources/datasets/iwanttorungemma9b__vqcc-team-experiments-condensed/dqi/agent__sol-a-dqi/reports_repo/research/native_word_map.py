"""Recover coefficient word lists from the first active scan accumulation."""
import json
from pathlib import Path
p=json.loads(Path('out/scan/native_profile.json').read_text())
scan=p['roots']['scan']; f=Path('/tmp/sol_dqiscan/cd71.kmx').open('rb'); f.seek(scan['offset'])
previous=[]
for ln,line in enumerate(f,scan['start']):
    if line==b'INFO_TAG "@enter:gf_iadd"\n':break
    previous.append((ln,line.decode().strip()))
acc=previous[-816:]; A={};B={}
for k in range(1,35):
    for bank,off in ((A,0),(B,12)):
        block=acc[(k-1)*24+off:(k-1)*24+off+12]
        parts=[s.split() for _,s in block]
        assert all(x[0]=='CX' and len(x)==3 for x in parts)
        source=[int(x[1][1:]) for x in parts];target=[int(x[2][1:]) for x in parts]
        if 0 in bank:assert bank[0]==target
        else:bank[0]=target
        bank[k]=source
result=dict(first_gf_iadd_line=ln,first_accumulation_line=acc[0][0],A=[A[k]for k in range(35)],B=[B[k]for k in range(35)])
allbits=sum(result['A']+result['B'],[])
assert len(allbits)==len(set(allbits))==840
result['scan_coefficient_work_bits']=[x for x in allbits if x>=840]
result['scan_noncoefficient_syndrome_bits']=[x for x in range(840)if x not in allbits]
Path('out/scan/word_map.json').write_text(json.dumps(result,indent=2)+'\n')
print('first accumulation',acc[0][0],'A0',A[0],'B0',B[0])
print('work coefficient bits',result['scan_coefficient_work_bits'])
print('other syndrome bits',result['scan_noncoefficient_syndrome_bits'])
