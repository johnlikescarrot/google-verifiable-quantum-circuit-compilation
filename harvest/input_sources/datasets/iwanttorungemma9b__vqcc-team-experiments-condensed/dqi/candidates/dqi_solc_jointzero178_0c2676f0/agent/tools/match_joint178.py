import json,time,hashlib
from pathlib import Path
from joint182_extract import extract,solve,span,apply,inverse_columns
oldlines=Path('out/work/joint_0.txt').read_text().splitlines();old=[tuple(map(int,s.split()))for s in oldlines[1:]];assert len(old)==182
new=json.load(open('out/work/joint_zero178.json'))['terms'];assert len(new)==178
sites=json.load(open('out/work/joint182_sites.json'));src=Path('/tmp/solc_best.kmx').open('rb');result=[];t=time.time()
for idx,site in enumerate(sites):
 src.seek(site['offset']);data=src.read(site['end_offset']-site['offset']).decode();r=dict(site)
 try:
  terms,outs,cliff=extract(data)
  A,ra=solve([(a,x)for(a,b,w),(x,y)in zip(old,terms)],24);B,rb=solve([(b,y)for(a,b,w),(x,y)in zip(old,terms)],24)
  assert ra==rb==24
  C,rc=solve([(w,v)for(a,b,w),v in zip(old,outs)],48)
  for(a,b,w),(x,y),v in zip(old,terms,outs):assert apply(A,a)==x and apply(B,b)==y and apply(C,w)==v
  sa={i for i in range(892)if any(x>>(i+1)&1 for x in A)};sb={i for i in range(892)if any(x>>(i+1)&1 for x in B)}
  assert len(sa)==len(sb)==24 and not(sa&sb),(len(sa),len(sb),len(sa&sb))
  source=sum(1<<i for i in sa|sb);assert not any(w&source for w in C)
  def cols(forms,ss):return[sum(((x>>(i+1))&1)<<j for j,x in enumerate(forms))for i in sorted(ss)]
  PA,PB=cols(A,sa),cols(B,sb);inverse_columns(PA);inverse_columns(PB)
  effective=sum(bool(apply(C,w))for a,b,w in new)
  r.update(status='EXACT_MATCH',A=A,B=B,C=C,sourceA=sorted(sa),sourceB=sorted(sb),PA=PA,PB=PB,constA=sum((x&1)<<j for j,x in enumerate(A)),constB=sum((x&1)<<j for j,x in enumerate(B)),output_rank=rc,effective_T=effective,original_sha256=hashlib.sha256(data.encode()).hexdigest(),clifford_count=len(cliff))
 except Exception as exc:r.update(status='NO_MATCH',reason=str(exc),error_type=type(exc).__name__)
 result.append(r)
 print(idx,site['start'],r['status'],r.get('effective_T'),r.get('reason',''),flush=True)
Path('out/work/joint178_site_proofs.json').write_text(json.dumps(dict(sites=result,wall=time.time()-t),indent=2)+'\n')
print('DONE',len(result),'matched',sum(r['status']=='EXACT_MATCH'for r in result), 'Tsave',sum(182-r['effective_T']for r in result if r['status']=='EXACT_MATCH'),time.time()-t,flush=True)
