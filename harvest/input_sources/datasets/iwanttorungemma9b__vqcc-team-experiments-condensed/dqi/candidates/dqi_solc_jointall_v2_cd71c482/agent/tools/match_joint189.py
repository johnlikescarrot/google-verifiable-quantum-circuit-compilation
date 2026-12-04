"""Match each 189-T stream to a certified source tensor exactly."""
import json,time,hashlib,functools
from pathlib import Path
from joint182_extract import extract,solve,apply,inverse_columns
root=Path('bundle/dqi_lean_v3/lean_v3_source/parent/parent/parent/parent/packet/blocks/dqi/carry-q26-892/source/exp/next/a23')
olds={}
for name in ['joint_mixed_tensors.json','joint_mixed_extra_tensors.json']:
    olds.update({int(c):ts for c,ts in json.loads((root/name).read_text())['terms'].items()})
news={c:json.loads(Path(f'out/work/target_places/c{c}_tensor.json').read_text())['terms'] for c in olds}
sites=json.loads(Path('out/work/joint189_sites.json').read_text())
result=[];start=time.time()
with open('/tmp/solc_best.kmx','rb') as src:
    for index,site in enumerate(sites):
        src.seek(site['offset']);data=src.read(site['end_offset']-site['offset']).decode()
        terms,outs,cliff=extract(data,189)
        matched=None
        for c,old in olds.items():
            try:
                A,ra=solve([(a,x) for (a,b,w),(x,y) in zip(old,terms)],24)
                B,rb=solve([(b,y) for (a,b,w),(x,y) in zip(old,terms)],24)
                assert ra==rb==24
                C,rc=solve([(w,v) for (a,b,w),v in zip(old,outs)],48)
                for (a,b,w),(x,y),v in zip(old,terms,outs):
                    assert apply(A,a)==x and apply(B,b)==y and apply(C,w)==v
                sa={i for i in range(892) if any(x>>(i+1)&1 for x in A)}
                sb={i for i in range(892) if any(x>>(i+1)&1 for x in B)}
                assert len(sa)==len(sb)==24 and not sa&sb
                source=sum(1<<i for i in sa|sb)
                assert not any(w&source for w in C)
                def columns(forms,s):
                    return [sum(((x>>(i+1))&1)<<j for j,x in enumerate(forms)) for i in sorted(s)]
                PA,PB=columns(A,sa),columns(B,sb)
                inverse_columns(PA);inverse_columns(PB)
                effective=sum(bool(apply(C,w)) for a,b,w in news[c])
                assert effective==186
                matched=dict(site,c=c,status='EXACT_MATCH',A=A,B=B,C=C,sourceA=sorted(sa),sourceB=sorted(sb),
                    PA=PA,PB=PB,constA=sum((x&1)<<j for j,x in enumerate(A)),constB=sum((x&1)<<j for j,x in enumerate(B)),
                    output_rank=rc,effective_T=effective,original_sha256=hashlib.sha256(data.encode()).hexdigest(),clifford_count=len(cliff))
                break
            except (ValueError,AssertionError,StopIteration):
                continue
        assert matched is not None,site
        result.append(matched)
        print(index,site['start'],'EXACT_MATCH c',matched['c'],flush=True)
Path('out/work/joint189_site_proofs.json').write_text(json.dumps(dict(sites=result,wall=time.time()-start),indent=2)+'\n')
Path('out/work/joint189_old_tensors.json').write_text(json.dumps(olds,indent=2)+'\n')
print('DONE',len(result),'matched; T saving',3*len(result),'seconds',time.time()-start,flush=True)
